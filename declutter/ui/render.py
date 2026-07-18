CRITIC_PASS_THRESHOLD = 0.6  # mirrors declutter.planner.CRITIC_THRESHOLD


def build_pass_rows(pass_history: list[dict]) -> list[dict]:
    rows = []
    for entry in pass_history:
        metrics_score = entry["metrics"]["score"]
        metrics_pass = entry["metrics"]["passes_threshold"]
        critic_score = entry["critic_score"]
        critic_pass = critic_score >= CRITIC_PASS_THRESHOLD
        both_agree = metrics_pass and critic_pass

        if both_agree:
            agreement_text = "Both judges agree. This plan is good."
        elif not metrics_pass and critic_pass:
            agreement_text = "Not yet. Judge 1 caught a real problem. Trying again."
        elif metrics_pass and not critic_pass:
            agreement_text = "Not yet. Judge 2 wasn't convinced. Trying again."
        else:
            agreement_text = "Not yet. Both judges found problems. Trying again."

        rows.append({
            "pass_num": entry["pass"],
            "overall_pct": round(entry["combined_score"] * 100),
            "rules_pct": round(metrics_score * 100),
            "rules_pass": metrics_pass,
            "ai_pct": round(critic_score * 100),
            "ai_pass": critic_pass,
            "agree": both_agree,
            "agreement_text": agreement_text,
        })
    return rows


def pending_row(pass_num: int) -> dict:
    return {
        "pass_num": pass_num,
        "overall_pct": None,
        "rules_pct": None,
        "rules_pass": None,
        "ai_pct": None,
        "ai_pass": None,
        "agree": None,
        "agreement_text": "",
    }
