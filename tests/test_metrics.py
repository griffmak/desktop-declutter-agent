from declutter.metrics import compute_metrics


def _manifest(names):
    return [{"src_path": f"/x/{n}", "name": n} for n in names]


def _plan(assignments):
    # assignments: list of (filename, dest_folder)
    return [{"src_path": f"/x/{name}", "src_name": name, "dest_folder": folder}
            for name, folder in assignments]


def test_good_taxonomy_passes_threshold():
    manifest = _manifest([f"f{i}.txt" for i in range(10)])
    plan = _plan([
        (f"f{i}.txt", "Documents" if i < 4 else "Photos" if i < 8 else "Misc")
        for i in range(10)
    ])

    result = compute_metrics(manifest, plan)

    assert result["folder_count"] == 3
    assert result["max_depth"] == 1
    assert result["collision_count"] == 0
    assert result["passes_threshold"] is True
    assert result["score"] > 0.8


def test_everything_in_one_bucket_fails_threshold():
    manifest = _manifest([f"f{i}.txt" for i in range(10)])
    plan = _plan([(f"f{i}.txt", "Misc") for i in range(10)])

    result = compute_metrics(manifest, plan)

    assert result["max_bucket_pct"] == 1.0
    assert result["passes_threshold"] is False
    assert result["score"] < 0.8


def test_too_many_folders_fails_threshold():
    manifest = _manifest([f"f{i}.txt" for i in range(20)])
    plan = _plan([(f"f{i}.txt", f"Folder{i}") for i in range(20)])

    result = compute_metrics(manifest, plan)

    assert result["folder_count"] == 20
    assert result["passes_threshold"] is False


def test_excessive_nesting_fails_threshold():
    manifest = _manifest(["a.txt", "b.txt"])
    plan = _plan([("a.txt", "Documents/2024/Q1/Reports"), ("b.txt", "Photos")])

    result = compute_metrics(manifest, plan)

    assert result["max_depth"] == 4
    assert result["passes_threshold"] is False


def test_collision_detected_and_penalized():
    manifest = _manifest(["a.txt", "b.txt"])
    plan = [
        {"src_path": "/x/a.txt", "src_name": "same.txt", "dest_folder": "Docs"},
        {"src_path": "/y/b.txt", "src_name": "same.txt", "dest_folder": "Docs"},
    ]

    result = compute_metrics(manifest, plan)

    assert result["collision_count"] == 1
    assert result["passes_threshold"] is False


def test_empty_plan_returns_zeroed_result():
    result = compute_metrics([], [])
    assert result["folder_count"] == 0
    assert result["passes_threshold"] is False
    assert result["score"] == 0.0
