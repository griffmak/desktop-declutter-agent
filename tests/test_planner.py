from declutter.planner import run
from declutter.metrics import compute_metrics


def _manifest(n):
    return [{"src_path": f"/x/f{i}.txt", "name": f"f{i}.txt"} for i in range(n)]


def _bad_plan(manifest):
    # everything dumped into one bucket -> fails threshold
    return [{"src_path": m["src_path"], "src_name": m["name"], "dest_folder": "Misc"}
            for m in manifest]


def _good_plan(manifest):
    folders = ["Documents", "Photos", "Misc"]
    return [
        {"src_path": m["src_path"], "src_name": m["name"], "dest_folder": folders[i % 3]}
        for i, m in enumerate(manifest)
    ]


def test_converges_when_a_later_pass_crosses_threshold():
    manifest = _manifest(10)
    plans = [_bad_plan(manifest), _good_plan(manifest)]
    plan_calls = {"n": 0}

    def categorize_fn(mf, prior_feedback=None):
        plan = plans[plan_calls["n"]]
        plan_calls["n"] += 1
        return plan

    def critique_fn(mf, plan):
        # good critic score whenever the plan isn't the all-Misc dump
        is_bad = all(item["dest_folder"] == "Misc" for item in plan)
        return {"score": 0.3 if is_bad else 0.9, "feedback": "spread files out more"}

    result = run(manifest, categorize_fn, critique_fn, compute_metrics, max_passes=3)

    assert result.converged is True
    assert result.passes == 2
    assert result.plan == plans[1]


def test_returns_best_of_n_when_never_converges():
    manifest = _manifest(10)
    # pass 2 is the least-bad of three consistently-failing plans
    plans = [_bad_plan(manifest), _bad_plan(manifest), _bad_plan(manifest)]
    plan_calls = {"n": 0}
    scores = [0.2, 0.4, 0.1]

    def categorize_fn(mf, prior_feedback=None):
        plan = plans[plan_calls["n"]]
        plan_calls["n"] += 1
        return plan

    def critique_fn(mf, plan):
        idx = plan_calls["n"] - 1
        return {"score": scores[idx], "feedback": "still not good"}

    result = run(manifest, categorize_fn, critique_fn, compute_metrics, max_passes=3)

    assert result.converged is False
    assert result.passes == 3
    assert result.critic_score == 0.4


def test_pass_history_records_every_attempt():
    manifest = _manifest(6)

    def categorize_fn(mf, prior_feedback=None):
        return _bad_plan(manifest)

    def critique_fn(mf, plan):
        return {"score": 0.2, "feedback": "no"}

    result = run(manifest, categorize_fn, critique_fn, compute_metrics, max_passes=3)

    assert len(result.pass_history) == 3
    assert [h["pass"] for h in result.pass_history] == [1, 2, 3]


def test_prior_feedback_passed_to_next_categorize_call():
    manifest = _manifest(6)
    received_feedback = []

    def categorize_fn(mf, prior_feedback=None):
        received_feedback.append(prior_feedback)
        return _bad_plan(manifest)

    def critique_fn(mf, plan):
        return {"score": 0.2, "feedback": "spread it out"}

    run(manifest, categorize_fn, critique_fn, compute_metrics, max_passes=3)

    assert received_feedback[0] is None
    assert received_feedback[1] == "spread it out"
    assert received_feedback[2] == "spread it out"


def test_on_pass_called_once_per_completed_pass():
    manifest = _manifest(6)
    seen = []

    def categorize_fn(mf, prior_feedback=None):
        return _bad_plan(manifest)

    def critique_fn(mf, plan):
        return {"score": 0.2, "feedback": "no"}

    run(manifest, categorize_fn, critique_fn, compute_metrics, max_passes=3,
        on_pass=seen.append)

    assert len(seen) == 3
    assert [p["pass"] for p in seen] == [1, 2, 3]
    assert seen[0]["critic_score"] == 0.2


def test_on_pass_fires_for_the_converging_pass_then_stops():
    manifest = _manifest(10)
    plans = [_bad_plan(manifest), _good_plan(manifest)]
    plan_calls = {"n": 0}
    seen = []

    def categorize_fn(mf, prior_feedback=None):
        plan = plans[plan_calls["n"]]
        plan_calls["n"] += 1
        return plan

    def critique_fn(mf, plan):
        is_bad = all(item["dest_folder"] == "Misc" for item in plan)
        return {"score": 0.3 if is_bad else 0.9, "feedback": "spread files out more"}

    run(manifest, categorize_fn, critique_fn, compute_metrics, max_passes=3,
        on_pass=seen.append)

    assert len(seen) == 2
    assert seen[1]["combined_score"] > seen[0]["combined_score"]


def test_on_pass_not_called_for_empty_manifest():
    seen = []

    def categorize_fn(mf, prior_feedback=None):
        return []

    def critique_fn(mf, plan):
        return {"score": 0.0, "feedback": ""}

    run([], categorize_fn, critique_fn, compute_metrics, max_passes=3, on_pass=seen.append)

    assert seen == []


def test_on_pass_defaults_to_none_and_is_optional():
    manifest = _manifest(6)

    def categorize_fn(mf, prior_feedback=None):
        return _bad_plan(manifest)

    def critique_fn(mf, plan):
        return {"score": 0.2, "feedback": "no"}

    # no on_pass kwarg at all — must not raise
    result = run(manifest, categorize_fn, critique_fn, compute_metrics, max_passes=3)
    assert result.passes == 3


def test_empty_manifest_returns_immediately_without_api_calls():
    calls = {"categorize": 0, "critique": 0}

    def categorize_fn(mf, prior_feedback=None):
        calls["categorize"] += 1
        return []

    def critique_fn(mf, plan):
        calls["critique"] += 1
        return {"score": 0.0, "feedback": ""}

    result = run([], categorize_fn, critique_fn, compute_metrics, max_passes=3)

    assert calls["categorize"] == 0
    assert calls["critique"] == 0
    assert result.converged is False
    assert result.passes == 0
    assert result.plan == []
    assert result.pass_history == []
