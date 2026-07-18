from declutter.ui.render import build_pass_rows, pending_row


def _entry(pass_num, metrics_score, passes_threshold, critic_score):
    combined = 0.7 * metrics_score + 0.3 * critic_score
    return {
        "pass": pass_num,
        "metrics": {"score": metrics_score, "passes_threshold": passes_threshold},
        "critic_score": critic_score,
        "combined_score": combined,
    }


def test_both_judges_pass():
    row = build_pass_rows([_entry(1, 0.85, True, 0.97)])[0]
    assert row["pass_num"] == 1
    assert row["rules_pct"] == 85
    assert row["rules_pass"] is True
    assert row["ai_pct"] == 97
    assert row["ai_pass"] is True
    assert row["agree"] is True
    assert row["agreement_text"] == "Both judges agree. This plan is good."


def test_only_rules_fails():
    row = build_pass_rows([_entry(1, 0.65, False, 0.80)])[0]
    assert row["rules_pass"] is False
    assert row["ai_pass"] is True
    assert row["agree"] is False
    assert row["agreement_text"] == "Not yet. Judge 1 caught a real problem. Trying again."


def test_only_ai_fails():
    row = build_pass_rows([_entry(1, 0.90, True, 0.40)])[0]
    assert row["rules_pass"] is True
    assert row["ai_pass"] is False
    assert row["agree"] is False
    assert row["agreement_text"] == "Not yet. Judge 2 wasn't convinced. Trying again."


def test_both_fail():
    row = build_pass_rows([_entry(1, 0.40, False, 0.30)])[0]
    assert row["rules_pass"] is False
    assert row["ai_pass"] is False
    assert row["agree"] is False
    assert row["agreement_text"] == "Not yet. Both judges found problems. Trying again."


def test_overall_pct_rounds_combined_score():
    row = build_pass_rows([_entry(1, 0.85, True, 0.97)])[0]
    assert row["overall_pct"] == 89  # 0.7*0.85 + 0.3*0.97 = 0.886


def test_multiple_passes_preserve_order():
    entries = [_entry(1, 0.65, False, 0.80), _entry(2, 0.85, True, 0.97)]
    rows = build_pass_rows(entries)
    assert [r["pass_num"] for r in rows] == [1, 2]


def test_pending_row_has_no_scores():
    row = pending_row(3)
    assert row["pass_num"] == 3
    assert row["overall_pct"] is None
    assert row["agree"] is None
    assert row["agreement_text"] == ""
