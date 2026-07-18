# Desktop Declutter Agent — Streamlit Frontend Design

**Date:** 2026-07-18
**Status:** Approved (brainstormed with visual companion — mockups at `.superpowers/brainstorm/12615-1784404919/content/`, not committed, gitignored)
**Why this exists:** the demo video (see `wiki/pages/tools/desktop-declutter-agent.md`, "Video Track") needs to show a real GUI, not the CLI. Scope grew mid-build via `/grill-me` on 2026-07-18 — see `brainstorms/2026-07-18-desktop-declutter-sandbox-and-task13.md` for the discovery capture that seeded this design.

## Goal

A Streamlit app, "The File Sorter," that wraps the existing `declutter` package (scanner/planner/categorizer/critic/executor — already clean importable functions, not CLI-locked) with a 4-screen flow: pick a folder → see what's in it → watch Claude propose and refine a plan → apply it. No rewrite of any tested logic. Only new code: a UI layer, plus one small additive change to `planner.run()`.

## Screens

### 1. Folder picker
A button opens a native OS folder-choose dialog via `tkinter.filedialog.askdirectory()` (works fine invoked from a local Streamlit process — no extra dependency). No default path is pre-filled; the user picks any folder (Desktop, Downloads, etc.).

### 2. Scan results
Auto-runs `scanner.scan()` on folder selection. Two sections:
- **Eligible files** — normal list, these are what `plan`/`apply` will act on.
- **Flagged for review** — greyed out, separate section, filenames shown but *not* the reason (no keyword/pattern exposed) — makes the privacy filter visible without printing something like `divorce_settlement.pdf` next to why it matched.

### 3. Propose Plan — "Two Judges"
A "Propose Plan" button runs the categorize/critique retry loop (`planner.run()`, up to 3 passes). This is the screen that carries the video's honesty/retry-loop payoff beat, so its design is deliberately explicit about *why* there are two scores per pass, not just what they are — this took several iterations to land clearly with a plain-language explanation (see UI Copy below).

**Live updates:** `planner.run()` gets a new optional `on_pass` callback parameter — called once per completed pass with that pass's `{metrics, critic_score, combined_score}` dict (same shape already in `pass_history`). This is additive and backward-compatible: existing callers (the CLI) pass nothing and behavior is unchanged. The Streamlit screen passes a callback that updates `st.session_state` and triggers a rerender, so passes appear on screen as they actually complete — not narrated after the fact.

**Two Judges framing:** each pass shows two independently-computed scores, each out of 100, explicitly labeled as *quality scores, not confidence*:
- **Judge 1: Rules** — `metrics.compute_metrics()`'s deterministic score. Pure Python, no AI: checks for an overstuffed folder (>60% of files), too few/many folders (outside 2–15), nesting too deep (>2 levels), or filename collisions.
- **Judge 2: AI** — the critic's score. A second, separate Claude call that only ever sees the raw plan, never the categorizer's reasoning, so it can't just rubber-stamp its own logic.

Each judge shows a ✓/✗ mark (based on `passes_threshold` for Judge 1, `critic_score >= 0.6` for Judge 2) and each has a "?" info button (`st.popover()`, native, no dependency) with a one-line plain-language explainer. Below both scores, a narration line states whether they agree ("Both judges agree. This plan is good.") or not ("Not yet — Judge 1 caught a real problem... Trying again."). A one-time banner above the first pass states the mechanism directly: *"Two judges check every try. They never see each other's work. Both have to say yes before we call a plan done."*

**Non-convergence:** if `converged=False` after 3 passes, show the best-effort plan (`result.plan`) with a warning banner ("Didn't fully agree after 3 tries — review carefully before applying") — Apply is still allowed, mirroring the CLI's own behavior. Sort-Bot switches to its Frustrated pose.

**Plan display:** rendered folder tree (same shape as the CLI's `_render_tree`).

### 4. Apply
Single-click "Apply" button — no second confirmation, mirrors the CLI's existing `--yes` gate. Runs `executor.apply_plan()` for real. Success state + an "Undo" button that calls `executor.undo()`. Sort-Bot switches to Excited pose.

## Backend integration

- Thin UI layer only. `scanner`, `planner`, `categorizer`, `critic`, `executor`, `metrics` are called directly, unmodified except the one additive `on_pass` param on `planner.run()`.
- `plan.json` / `undo.jsonl` live in a per-session temp directory (`tempfile.mkdtemp()`, path kept in `st.session_state`) instead of the CLI's fixed `./plan.json` / `./undo.jsonl` — avoids one filming retake's undo log clobbering another's.

## Error handling

- **API failure** (retries exhausted in `api_utils.call_with_retry`, network down, missing/invalid `ANTHROPIC_API_KEY`): catch on the Propose Plan screen, show a plain-language error banner + an in-place **Retry** button that re-runs Propose Plan from scratch. No partial state to clean up since nothing was applied yet.
- **Non-convergence**: not treated as an error — see Screen 3 above.

## Visual design

- **Name:** "The File Sorter"
- **Palette — "Starfield Shooter":** deep navy/purple radial gradient background (`#1b1147` → `#05030f`) with a subtle scattered starfield, cyan body text (`#7ee8fa`), gold/orange accents (`#ffd23f` / `#ff8a00`) for buttons and highlights, purple borders (`#4b3fa8`).
- **Fonts:** Press Start 2P (titles, section labels, judge labels, score header) + VT323 (body text, buttons, file lists) — both via Google Fonts. Press Start 2P used sparingly at small sizes (8–14px) since it's unreadable at body-text scale.
- **Mascot — Sort-Bot:** Bender-(Futurama)-referenced design — cylindrical metallic torso, bent antenna with a glowing tip, dark visor-band eyes with glowing cyan pupils, a grille mouth, a gold chest light doubling as the palette's accent color. Reactive, 4 states:
  - **Idle** — default (folder picker, scan results screens), gentle float
  - **Working** — during Propose Plan passes, antenna pulses, eyes dart side to side
  - **Frustrated** — non-convergence: arms down at sides, furrowed angry brows, red-glowing eyes and antenna (not exasperated/shrugging — genuinely annoyed)
  - **Excited** — after successful Apply, arms thrown up, wide eyes, bouncing antenna

## UI copy notes (validated through iteration)

The "two scores per pass" concept needed several rounds of plain-language iteration to land — logged here so the implementation doesn't regress it:
- Never call the scores "confidence" — they're quality ratings from two different graders, not a statistical certainty measure. State this explicitly in the banner copy.
- Label the column "QUALITY SCORE" directly above the numbers, not just "%" with no header.
- Show *why* two checks exist (banner text above), not just two unlabeled bars — the mechanism itself needs to be stated, not left to be inferred.
- A concrete disagreement example (Judge 1 fails on Try 1, both pass on Try 2) is what actually made the concept click — worth preserving in the real implementation as the default/likely path rather than always converging on the first try in the demo data.

## Testing approach

Same TDD-per-task discipline as the CLI build (`docs/superpowers/plans/2026-07-15-desktop-declutter-agent.md` is the reference). Unit-testable pieces: the new `on_pass` callback wiring on `planner.run()`, temp-dir session management, error-handling branches. Streamlit's own rendering isn't meaningfully unit-testable — plan for a manual smoke-test step (mirroring Task 13 of the CLI build) before declaring the frontend done, run against a real folder with a real API key.

## Explicitly out of scope

- The filming sandbox (second macOS user account) — deferred until this is built and tested, per the already-confirmed sequencing in the wiki's Video Track section.
- Any mascot pose beyond the 4 listed.
- A "second are-you-sure" confirmation on Apply.
