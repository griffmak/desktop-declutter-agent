from dataclasses import dataclass, field

DETERMINISTIC_WEIGHT = 0.7
CRITIC_WEIGHT = 0.3
CRITIC_THRESHOLD = 0.6


@dataclass
class PlannerResult:
    plan: list
    metrics: dict
    critic_score: float
    combined_score: float
    passes: int
    converged: bool
    pass_history: list = field(default_factory=list)


def run(manifest, categorize_fn, critique_fn, compute_metrics_fn, max_passes=3, on_pass=None):
    # manifest is expected to already exclude manual_only files (cli.py's job,
    # since those never leave the machine); an empty manifest here means
    # nothing to categorize, so skip straight to a non-convergent no-op
    # result rather than burning categorize/critique calls on nothing.
    if not manifest:
        return PlannerResult(
            plan=[],
            metrics=compute_metrics_fn(manifest, []),
            critic_score=0.0,
            combined_score=0.0,
            passes=0,
            converged=False,
            pass_history=[],
        )

    best = None
    history = []
    prior_feedback = None

    for pass_num in range(1, max_passes + 1):
        plan = categorize_fn(manifest, prior_feedback=prior_feedback)
        pass_metrics = compute_metrics_fn(manifest, plan)
        critic_result = critique_fn(manifest, plan)
        critic_score = critic_result["score"]
        combined = DETERMINISTIC_WEIGHT * pass_metrics["score"] + CRITIC_WEIGHT * critic_score

        history.append({
            "pass": pass_num,
            "metrics": pass_metrics,
            "critic_score": critic_score,
            "combined_score": combined,
        })

        if on_pass is not None:
            on_pass(history[-1])

        if best is None or combined > best["combined_score"]:
            best = {
                "plan": plan,
                "metrics": pass_metrics,
                "critic_score": critic_score,
                "combined_score": combined,
            }

        converged = pass_metrics["passes_threshold"] and critic_score >= CRITIC_THRESHOLD
        if converged:
            return PlannerResult(
                plan=plan,
                metrics=pass_metrics,
                critic_score=critic_score,
                combined_score=combined,
                passes=pass_num,
                converged=True,
                pass_history=history,
            )

        prior_feedback = critic_result["feedback"]

    return PlannerResult(
        plan=best["plan"],
        metrics=best["metrics"],
        critic_score=best["critic_score"],
        combined_score=best["combined_score"],
        passes=max_passes,
        converged=False,
        pass_history=history,
    )
