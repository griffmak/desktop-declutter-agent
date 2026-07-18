from declutter import executor, fixture_generator, metrics, planner, scanner


def test_full_round_trip_scan_plan_apply_undo(tmp_path):
    fixture_generator.generate_fixture(tmp_path, mess_level="medium", seed=42)

    manifest = scanner.scan(tmp_path)
    eligible = [m for m in manifest if not m["manual_only"]]
    manual = [m for m in manifest if m["manual_only"]]
    assert len(eligible) > 0
    assert len(manual) > 0  # fixture generator seeds some sensitive-looking names

    original_checksums = {
        m["src_path"]: _checksum(m["src_path"]) for m in eligible
    }

    def categorize_fn(mf, prior_feedback=None):
        # deterministic stub taxonomy: split evenly across 3 folders by index
        folders = ["Documents", "Photos", "Misc"]
        return [
            {"src_path": m["src_path"], "dest_folder": folders[i % 3]}
            for i, m in enumerate(mf)
        ]

    def critique_fn(mf, plan):
        return {"score": 0.9, "feedback": "well organized"}

    result = planner.run(eligible, categorize_fn, critique_fn, metrics.compute_metrics)
    assert result.converged is True

    undo_log = tmp_path / "undo.jsonl"
    executor.apply_plan(result.plan, tmp_path, undo_log)

    for m in eligible:
        assert not __import__("pathlib").Path(m["src_path"]).exists()

    executor.undo(undo_log)

    for m in eligible:
        restored_path = __import__("pathlib").Path(m["src_path"])
        assert restored_path.exists()
        assert _checksum(str(restored_path)) == original_checksums[m["src_path"]]


def _checksum(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def test_planner_actually_improves_score_pass_over_pass(tmp_path):
    """This is the evidence backing the video's honesty claim: the retry loop
    must produce a measurably better deterministic score on a later pass,
    not just look different."""
    fixture_generator.generate_fixture(tmp_path, mess_level="medium", seed=7)
    manifest = scanner.scan(tmp_path)
    eligible = [m for m in manifest if not m["manual_only"]]

    def bad_categorize(mf, prior_feedback=None):
        return [{"src_path": m["src_path"], "dest_folder": "Everything"} for m in mf]

    def good_categorize(mf, prior_feedback=None):
        folders = ["Documents", "Photos", "Misc"]
        return [{"src_path": m["src_path"], "dest_folder": folders[i % 3]}
                for i, m in enumerate(mf)]

    calls = {"n": 0}

    def categorize_fn(mf, prior_feedback=None):
        calls["n"] += 1
        return bad_categorize(mf) if calls["n"] == 1 else good_categorize(mf)

    def critique_fn(mf, plan):
        is_bad = len({item["dest_folder"] for item in plan}) == 1
        return {"score": 0.2 if is_bad else 0.9, "feedback": "use more than one folder"}

    result = planner.run(eligible, categorize_fn, critique_fn, metrics.compute_metrics)

    first_pass_score = result.pass_history[0]["metrics"]["score"]
    final_pass_score = result.pass_history[-1]["metrics"]["score"]
    assert final_pass_score > first_pass_score
    assert result.converged is True
