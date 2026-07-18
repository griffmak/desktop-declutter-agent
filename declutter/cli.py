import argparse
import json
import os
from collections import defaultdict
from pathlib import Path

import anthropic

from declutter import categorizer, critic, executor, metrics, planner, scanner

DEFAULT_MODEL = os.environ.get("DECLUTTER_MODEL", "claude-sonnet-5")


def _make_client():
    return anthropic.Anthropic()


def _render_tree(plan, directory):
    by_folder = defaultdict(list)
    for item in plan:
        by_folder[item["dest_folder"]].append(Path(item["src_path"]).name)
    lines = [f"{directory}/"]
    for folder in sorted(by_folder):
        lines.append(f"  {folder}/")
        for name in sorted(by_folder[folder]):
            lines.append(f"    {name}")
    return "\n".join(lines)


def cmd_scan(args):
    manifest = scanner.scan(args.directory)
    manual = [m for m in manifest if m["manual_only"]]
    auto = [m for m in manifest if not m["manual_only"]]
    print(f"Scanned {args.directory}: {len(manifest)} files "
          f"({len(auto)} eligible, {len(manual)} routed to manual review)")
    for m in manifest:
        flag = " [MANUAL REVIEW]" if m["manual_only"] else ""
        print(f"  {m['name']}{flag}")


def cmd_plan(args):
    manifest = scanner.scan(args.directory)
    eligible = [m for m in manifest if not m["manual_only"]]
    client = _make_client()

    def categorize_fn(mf, prior_feedback=None):
        return categorizer.propose_plan(mf, client, model=DEFAULT_MODEL,
                                         prior_feedback=prior_feedback)

    def critique_fn(mf, plan):
        return critic.score_plan(mf, plan, client, model=DEFAULT_MODEL)

    result = planner.run(eligible, categorize_fn, critique_fn, metrics.compute_metrics)

    output = {
        "plan": result.plan,
        "metrics": result.metrics,
        "critic_score": result.critic_score,
        "passes": result.passes,
        "converged": result.converged,
    }
    Path(args.out).write_text(json.dumps(output, indent=2))

    print(_render_tree(result.plan, args.directory))
    if not result.converged:
        print(f"\nWARNING: plan did not converge on the quality threshold "
              f"after {result.passes} passes. Review carefully before applying.")
    print(f"\nPlan written to {args.out}")


def _load_plan(plan_file):
    try:
        text = Path(plan_file).read_text()
    except FileNotFoundError:
        print(f"Error: plan file not found: {plan_file}")
        raise SystemExit(1)
    try:
        plan_data = json.loads(text)
    except json.JSONDecodeError as exc:
        print(f"Error: {plan_file} is not valid JSON: {exc}")
        raise SystemExit(1)
    if not isinstance(plan_data, dict) or "plan" not in plan_data:
        print(f"Error: {plan_file} is missing the expected \"plan\" key")
        raise SystemExit(1)
    return plan_data["plan"]


def cmd_apply(args):
    plan = _load_plan(args.plan_file)
    if not args.yes:
        print(_render_tree(plan, args.directory))
        print("\nRe-run with --yes to apply this plan.")
        return
    executor.apply_plan(plan, args.directory, args.undo_log)
    print(f"Applied plan. Undo log: {args.undo_log}")


def cmd_undo(args):
    executor.undo(args.undo_log)
    print("Undo complete.")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="declutter")
    sub = parser.add_subparsers(dest="command", required=True)

    p_scan = sub.add_parser("scan")
    p_scan.add_argument("directory")
    p_scan.set_defaults(func=cmd_scan)

    p_plan = sub.add_parser("plan")
    p_plan.add_argument("directory")
    p_plan.add_argument("--out", default="plan.json")
    p_plan.set_defaults(func=cmd_plan)

    p_apply = sub.add_parser("apply")
    p_apply.add_argument("plan_file")
    p_apply.add_argument("directory")
    p_apply.add_argument("--undo-log", default="undo.jsonl")
    p_apply.add_argument("--yes", action="store_true")
    p_apply.set_defaults(func=cmd_apply)

    p_undo = sub.add_parser("undo")
    p_undo.add_argument("undo_log")
    p_undo.set_defaults(func=cmd_undo)

    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
