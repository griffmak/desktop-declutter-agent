# Desktop Declutter Agent — Design

**Date:** 2026-07-15
**Status:** Approved for planning

## Purpose

Two goals, one build:

1. A real, usable CLI tool that reorganizes a messy desktop/folder into sensible categories.
2. A short video with an honest "getting better" narrative: Act 1 shows a real early attempt failing in a relatable way, Act 2 briefly shows the fix, Act 3 is a montage of the finished tool cleaning several different messy desktops back-to-back.

**Hard constraint:** the video's "it got better" claim must be earned by a real engineering mechanism — the self-critique/retry loop must actually improve categorization quality pass-over-pass, not just look like it did for the camera.

## Architecture

Python CLI, four stages: **scan → propose-and-critique loop → plan review → execute-with-undo**.

The categorize/critique loop is split into a **deterministic layer** and an **LLM layer**, per an independent design review (see "Review findings addressed" below) — a single model grading its own taxonomy proposal is not a trustworthy signal of real improvement on its own.

## Components

- **`fixture_generator.py`** — builds synthetic messy-desktop folders at tunable "mess levels" (realistic fake filenames/types, zero real personal data). Uses a **seeded RNG** so the same "before" state is reproducible across filming retakes and test runs. Used both for filming and for the tool's own test suite.

- **`scanner.py`** — walks the target directory, builds a manifest of filename/extension/size/mtime only (never reads file contents). Excludes symlinks (prevents traversal outside the target directory or infinite loops) and OS metadata files (`.DS_Store`, `Thumbs.db`) by default. Runs every filename through a **privacy pre-filter** — a keyword/regex screen for financial, legal, medical, or SSN-like patterns — before anything is sent to the API; flagged files are routed to a manual-only bucket and never leave the machine.

- **`categorizer.py`** — Claude call proposing a folder taxonomy + per-file assignment from the (filtered) manifest.

- **`metrics.py`** — pure Python, deterministic scoring of a proposed taxonomy: max single-bucket percentage, folder count within a sane range, max nesting depth, destination-name collision count. This is the primary, defensible "did it actually get better" signal — computed in code, not judged by the same model family that made the proposal.

- **`critic.py`** — a second Claude call providing semantic judgment only (e.g., "does `Screenshots_2024` belong with `Design_Assets`?"), given the categorizer's raw plan but not its rationale, to avoid anchoring. Produces a secondary score + feedback, deliberately separate from the deterministic metrics.

- **`planner.py`** — orchestrates the categorize → critique retry loop, capped at 3 passes, logging both the deterministic and LLM score per pass. If no pass crosses the quality threshold, the planner surfaces the **best-of-N result with an explicit "did not converge" flag** — it never silently ships whatever pass 3 happened to produce.

- **`executor.py`** — applies an approved plan. Re-stats each file immediately before moving it (guards against a stale manifest if something changed between scan and execute). Detects and auto-suffixes destination-name collisions during planning, not execution. Merges into destination folders that already exist rather than clobbering them. Verifies a checksum before deleting the source when a cross-filesystem move degrades to copy+delete. Writes an **append-only, per-file undo log** — updated after every single successful move (status: done/failed/skipped) — rather than one static manifest written before execution, so a crash mid-run still yields an exact undo.

- **`cli.py`** — `declutter scan`, `declutter plan`, `declutter apply`, `declutter undo`. The plan is rendered as a human-readable tree/diff for review — not raw JSON — so the human-approval gate is actually usable.

## Data flow

target dir → file manifest (privacy-filtered, symlinks/OS-metadata excluded) → categorize/critique loop (deterministic + LLM score per pass, capped at 3) → `plan.json` + human-readable tree → user review/approval → executor (re-stat, collision-safe, checksum-verified moves) → append-only undo log.

## Safety

- Metadata-only payload to the API — filenames themselves are pre-screened by the privacy filter before ever leaving the machine.
- Preview-then-execute is the hard default; `apply` requires explicit confirmation.
- Symlinks excluded from traversal; tool never operates outside the single target directory it's given.
- Collision detection happens at planning time, not mid-execution.
- The undo log is append-only and survives partial failure — a crash on move #40 of 100 still leaves an exact record of what to revert.

## Testing / verification

- Run against fixture desktops at several mess levels before ever filming.
- Verify the deterministic metrics actually trend better pass-over-pass on test fixtures — this is the evidence backing the video's honesty claim, not a visual trick.
- Verify `undo` restores exact original state via checksum compare, including after a simulated mid-run failure.
- Verify destination-name collisions resolve safely (auto-suffix, no silent overwrite).
- Verify symlinks and OS metadata files are excluded from every run.
- Verify the non-convergence path surfaces best-of-N + an explicit flag rather than silently shipping pass 3.

## Review findings addressed

An independent Software Architect review (see the `second-opinion` skill, first used to produce this) flagged five issues in the original draft, all folded in above:

1. Critic/categorizer blind-spot risk → split into deterministic metrics + a narrower LLM semantic layer, fed the raw plan only.
2. Executor race/collision/undo gaps → re-stat before move, plan-time collision detection, checksum-verified cross-filesystem moves, append-only per-file undo log.
3. "Metadata-only" overstated its privacy protection (filenames themselves can leak) → added a pre-flight filename privacy filter routing sensitive-looking files to a manual-only bucket.
4. Loop fairness gaps (undefined non-convergence behavior, non-reproducible fixtures) → explicit best-of-N + "did not converge" flag, seeded RNG in the fixture generator.
5. Misc gaps (OS metadata files, pre-existing destination folders, unreviewable raw-JSON plan output) → excluded by default, merge instead of clobber, human-readable tree/diff for review.

## Video production (separate track)

Once the tool exists and passes its own test suite, the video itself — the 3-act arc (real failure → the fix, told fast → montage of the finished tool across several synthetic desktops) — is a separate deliverable produced through OpenMontage's pipeline system, not part of this spec. It depends on this tool existing and working first.
