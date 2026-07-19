# Desktop Declutter Agent: UI broken / what next — Grill Notes
Date: 2026-07-19 · Goal: decide what to actually do next, given UI polish gaps + non-working plan review

## Verified ground truth (Claude, via Playwright, before grilling)
- Entry point is `streamlit_app.py`, NOT `declutter/ui/app.py` (app.py defines main() but never calls it)
- `watchdog` now installed — Streamlit hot reload works; the "my edit silently didn't apply" failure class is gone
- Screen 1 renders correctly: hero frame full-width, bot right-side w/ BOTH arms visible, 9 drifting sprites, title left, no horizontal overflow
- Screen 1 cosmetic issues: (a) white Streamlit header bar above dark hero, (b) CHOOSE A FOLDER purple box overhangs hero frame bottom border + double-border looks accidental, (c) READY=VT323 vs button=Press Start 2P, two different pixel fonts
- Running server has ZERO ANTHROPIC_API_KEY in env — this is why no plans get reviewed. Confirmed via `ps eww`.
- Claude's shell has no ANTHROPIC_API_KEY. Claude cannot test the plan flow. Only Griffin can.
- Screens 2-4 UNVERIFIED (native folder dialog not headless-drivable)
- git: clean, HEAD=f3cdb91, hero tuning IS committed. Not yet pushed.

## Summary / key decisions
(running)

## Q&A log

## Open flags (pending input)

## Screens 2-4 VERIFIED (via throwaway probe harness on :8502, pre-seeded session_state)
- `:has(.hero-frame)` width control WORKS. Screens 2/3 = 780px, centered (x=366). Not stretched.
- Screen 2: title, path, 40-file list, corner-bot + READY all render correctly
- Screen 3: judges banner, JUDGE/QUALITY SCORE header, TRY 1/2/3 pending blocks, bars all render correctly

### ROOT CAUSE of "the UI looks off"
All button/widget styling was scoped to `:has(.hero-frame)` = SCREEN 1 ONLY (my Task 5 decision).
=> Screens 2/3/4 render Streamlit DEFAULT WHITE widgets on the dark pixel theme:
   - `? Judge 1: Rules` / `? Judge 2: AI` popovers = white pills
   - `PROPOSE PLAN` / `APPLY` / `UNDO` / `RETRY` buttons = default white
White Streamlit header bar also present on ALL screens.

### Remaining work (all CSS in theme.py, all self-verifiable now)
1. Hide white Streamlit header bar (global) — 2 lines
2. Un-scope button styling from :has(.hero-frame) so screens 2-4 get it — ~10 lines
3. Style st.popover to match theme — ~5 lines
4. Screen 1: button purple box overhangs hero frame bottom border — 1 line
5. Screens 2-4: mascot is centered, title is left-aligned — mismatched — 1-2 lines
Estimate: 30-45 min including Playwright verification.

### STILL UNVERIFIED (Griffin only — Claude has no API key)
- Does scan -> categorize -> critique -> converge -> apply actually work with real API calls?
- CLI is 13/13 tested so core logic is proven; UI only wires it. Risk assessed LOW but NOT zero.
