# Desktop Declutter Agent — Streamlit Frontend Implementation Plan

**Status (2026-07-19): Tasks 1–8 executed and committed (95/95 tests). Task 9's manual smoke test found 3 real bugs and triggered an approved Screen 1 visual redesign — both are superseded into a dedicated follow-up plan: `docs/superpowers/plans/2026-07-19-desktop-declutter-frontend-fixes.md`. Execute that plan next; this one is otherwise complete.**

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build "The File Sorter," a Streamlit GUI wrapping the existing `declutter` package (scanner/planner/categorizer/critic/executor) with a 4-screen flow (folder picker → scan results → propose plan → apply), so the demo video has a real app to film instead of the CLI.

**Architecture:** A thin `declutter/ui/` sub-package holds all new logic, split into small testable pure-function modules (`session.py`, `mascot.py`, `folder_picker.py`, `render.py`, `theme.py`) plus one Streamlit-glue module (`app.py`) that wires them together. Only one existing file changes: `declutter/planner.py` gets a backward-compatible optional `on_pass` callback so the UI can show live pass-by-pass scores.

**Tech Stack:** Streamlit (>=1.32, for `st.popover`), `tkinter` (stdlib, native OS folder dialog), existing `declutter` package and `anthropic` SDK — no other new dependencies.

## Global Constraints

- App name is exactly "The File Sorter" everywhere it appears on screen.
- Score copy must never imply confidence/certainty — always "quality score out of 100," per the approved spec's validated UI-copy notes.
- Judge labels are exactly "Judge 1: Rules" and "Judge 2: AI".
- `Judge 1: Rules` pass/fail uses `metrics["passes_threshold"]`; `Judge 2: AI` pass/fail uses `critic_score >= 0.6` (mirrors `declutter.planner.CRITIC_THRESHOLD`).
- Apply has exactly one click, no second confirmation (mirrors the CLI's own `--yes` gate).
- `plan.json` / `undo.jsonl` live in a per-session temp directory, never the fixed CLI defaults.
- No rewrite of any existing tested module — `planner.py`'s only change is one additive, backward-compatible parameter.

---

## Task 1: Add Streamlit dependency and verify the environment

**Files:**
- Modify: `pyproject.toml`

**Interfaces:**
- Produces: a working `streamlit` import and a working `tkinter` import inside `.venv`, which every later task's manual verification depends on.

- [x] **Step 1: Add the dependency**

In `pyproject.toml`, change:

```toml
dependencies = [
    "anthropic>=0.40.0",
]
```

to:

```toml
dependencies = [
    "anthropic>=0.40.0",
    "streamlit>=1.32.0",
]
```

- [x] **Step 2: Install it into the project's venv**

Run: `.venv/bin/pip install -e ".[dev]"`
Expected: installs `streamlit` and its dependencies with no errors, ending in a line like `Successfully installed streamlit-...`

- [x] **Step 3: Verify both imports work**

Run: `.venv/bin/python -c "import streamlit; import tkinter; print('OK')"`
Expected: prints `OK`. If `tkinter` fails to import (rare on Homebrew Python without `python-tk`), stop and run `brew install python-tk@3.11`, then retry — do not proceed past this step until it prints `OK`, since Task 5 depends on it.

- [x] **Step 4: Commit**

```bash
git add pyproject.toml
git commit -m "chore(deps): add streamlit for the frontend"
```

---

## Task 2: Add a live progress callback to `planner.run()`

**Files:**
- Modify: `declutter/planner.py`
- Test: `tests/test_planner.py`

**Interfaces:**
- Consumes: nothing new — same `manifest, categorize_fn, critique_fn, compute_metrics_fn, max_passes` as today.
- Produces: `run(..., on_pass=None)` — when `on_pass` is a callable, it's invoked with the pass's history entry (`{"pass": int, "metrics": dict, "critic_score": float, "combined_score": float}`) immediately after that pass completes, including the pass that causes convergence. Called zero times for an empty manifest. `on_pass=None` (the default) preserves today's exact behavior — this is what Task 8's UI layer will pass a real callback into.

- [x] **Step 1: Write the failing tests**

Add to `tests/test_planner.py`:

```python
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
```

- [x] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/python -m pytest tests/test_planner.py -v -k on_pass`
Expected: `FAIL` — `TypeError: run() got an unexpected keyword argument 'on_pass'`

- [x] **Step 3: Add the parameter**

In `declutter/planner.py`, change the function signature:

```python
def run(manifest, categorize_fn, critique_fn, compute_metrics_fn, max_passes=3):
```

to:

```python
def run(manifest, categorize_fn, critique_fn, compute_metrics_fn, max_passes=3, on_pass=None):
```

Then, immediately after the existing `history.append({...})` block (right before the `if best is None or combined > best["combined_score"]:` line), add:

```python
        if on_pass is not None:
            on_pass(history[-1])
```

- [x] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/python -m pytest tests/test_planner.py -v`
Expected: all tests `PASS`, including the 4 new ones and the pre-existing ones.

- [x] **Step 5: Run the full suite to confirm no regressions**

Run: `.venv/bin/python -m pytest -v`
Expected: all tests pass (70 pre-existing + 4 new = 74).

- [x] **Step 6: Commit**

```bash
git add declutter/planner.py tests/test_planner.py
git commit -m "feat(planner): add optional on_pass callback for live progress"
```

---

## Task 3: Per-session temp file paths

**Files:**
- Create: `declutter/ui/__init__.py`
- Create: `declutter/ui/session.py`
- Test: `tests/test_session.py`

**Interfaces:**
- Produces: `new_session_paths() -> dict` with keys `"tmp_dir"` (`Path`, a fresh temp directory), `"plan_path"` (`Path`, `tmp_dir / "plan.json"`), `"undo_log_path"` (`Path`, `tmp_dir / "undo.jsonl"`). Task 8 calls this once per new folder selection and stores the result in `st.session_state`.

- [x] **Step 1: Create the empty package init**

Create `declutter/ui/__init__.py` (empty file).

- [x] **Step 2: Write the failing test**

Create `tests/test_session.py`:

```python
from declutter.ui.session import new_session_paths


def test_returns_paths_inside_a_real_temp_dir():
    paths = new_session_paths()
    assert paths["tmp_dir"].is_dir()
    assert paths["plan_path"].parent == paths["tmp_dir"]
    assert paths["undo_log_path"].parent == paths["tmp_dir"]
    assert paths["plan_path"].name == "plan.json"
    assert paths["undo_log_path"].name == "undo.jsonl"


def test_each_call_gets_its_own_directory():
    first = new_session_paths()
    second = new_session_paths()
    assert first["tmp_dir"] != second["tmp_dir"]
```

- [x] **Step 3: Run test to verify it fails**

Run: `.venv/bin/python -m pytest tests/test_session.py -v`
Expected: `FAIL` with `ModuleNotFoundError: No module named 'declutter.ui.session'`

- [x] **Step 4: Write the implementation**

Create `declutter/ui/session.py`:

```python
import tempfile
from pathlib import Path


def new_session_paths() -> dict:
    tmp_dir = Path(tempfile.mkdtemp(prefix="declutter_ui_"))
    return {
        "tmp_dir": tmp_dir,
        "plan_path": tmp_dir / "plan.json",
        "undo_log_path": tmp_dir / "undo.jsonl",
    }
```

- [x] **Step 5: Run test to verify it passes**

Run: `.venv/bin/python -m pytest tests/test_session.py -v`
Expected: both tests `PASS`

- [x] **Step 6: Commit**

```bash
git add declutter/ui/__init__.py declutter/ui/session.py tests/test_session.py
git commit -m "feat(ui): add per-session temp file paths"
```

---

## Task 4: Mascot pose mapping

**Files:**
- Create: `declutter/ui/mascot.py`
- Test: `tests/test_mascot.py`

**Interfaces:**
- Produces: pose constants `IDLE`, `WORKING`, `FRUSTRATED`, `EXCITED` (strings `"idle"`, `"working"`, `"frustrated"`, `"excited"`); status constants `STATUS_IDLE`, `STATUS_PROPOSING`, `STATUS_CONVERGED`, `STATUS_NON_CONVERGED`, `STATUS_APPLIED`; and `mascot_pose_for(status: str) -> str`, which Task 8 calls with `st.session_state.status` to decide which pose CSS class to render.

- [x] **Step 1: Write the failing test**

Create `tests/test_mascot.py`:

```python
import pytest

from declutter.ui.mascot import (
    mascot_pose_for,
    STATUS_IDLE, STATUS_PROPOSING, STATUS_CONVERGED, STATUS_NON_CONVERGED, STATUS_APPLIED,
    IDLE, WORKING, FRUSTRATED, EXCITED,
)


def test_idle_status_shows_idle_pose():
    assert mascot_pose_for(STATUS_IDLE) == IDLE


def test_proposing_status_shows_working_pose():
    assert mascot_pose_for(STATUS_PROPOSING) == WORKING


def test_converged_status_shows_idle_pose():
    assert mascot_pose_for(STATUS_CONVERGED) == IDLE


def test_non_converged_status_shows_frustrated_pose():
    assert mascot_pose_for(STATUS_NON_CONVERGED) == FRUSTRATED


def test_applied_status_shows_excited_pose():
    assert mascot_pose_for(STATUS_APPLIED) == EXCITED


def test_unknown_status_raises_value_error():
    with pytest.raises(ValueError):
        mascot_pose_for("not-a-real-status")
```

- [x] **Step 2: Run test to verify it fails**

Run: `.venv/bin/python -m pytest tests/test_mascot.py -v`
Expected: `FAIL` with `ModuleNotFoundError: No module named 'declutter.ui.mascot'`

- [x] **Step 3: Write the implementation**

Create `declutter/ui/mascot.py`:

```python
IDLE = "idle"
WORKING = "working"
FRUSTRATED = "frustrated"
EXCITED = "excited"

STATUS_IDLE = "idle"
STATUS_PROPOSING = "proposing"
STATUS_CONVERGED = "converged"
STATUS_NON_CONVERGED = "non_converged"
STATUS_APPLIED = "applied"

_POSE_BY_STATUS = {
    STATUS_IDLE: IDLE,
    STATUS_PROPOSING: WORKING,
    STATUS_CONVERGED: IDLE,
    STATUS_NON_CONVERGED: FRUSTRATED,
    STATUS_APPLIED: EXCITED,
}


def mascot_pose_for(status: str) -> str:
    try:
        return _POSE_BY_STATUS[status]
    except KeyError:
        raise ValueError(f"unknown app status: {status!r}") from None
```

- [x] **Step 4: Run test to verify it passes**

Run: `.venv/bin/python -m pytest tests/test_mascot.py -v`
Expected: all 6 tests `PASS`

- [x] **Step 5: Commit**

```bash
git add declutter/ui/mascot.py tests/test_mascot.py
git commit -m "feat(ui): add mascot pose mapping"
```

---

## Task 5: Native folder picker

**Files:**
- Create: `declutter/ui/folder_picker.py`
- Test: `tests/test_folder_picker.py`

**Interfaces:**
- Produces: `pick_folder(dialog_fn=None) -> str | None`. `dialog_fn` defaults to a real `tkinter` dialog opener; tests inject a fake. Returns `None` when the dialog is cancelled (tkinter's `askdirectory()` returns `""` on Cancel), otherwise the chosen path string. Task 8 calls `pick_folder()` with no arguments.

- [x] **Step 1: Write the failing test**

Create `tests/test_folder_picker.py`:

```python
from declutter.ui.folder_picker import pick_folder


def test_returns_path_when_a_folder_is_chosen():
    assert pick_folder(dialog_fn=lambda: "/Users/x/Desktop") == "/Users/x/Desktop"


def test_returns_none_when_dialog_is_cancelled():
    assert pick_folder(dialog_fn=lambda: "") is None
```

- [x] **Step 2: Run test to verify it fails**

Run: `.venv/bin/python -m pytest tests/test_folder_picker.py -v`
Expected: `FAIL` with `ModuleNotFoundError: No module named 'declutter.ui.folder_picker'`

- [x] **Step 3: Write the implementation**

Create `declutter/ui/folder_picker.py`:

```python
def _real_dialog() -> str:
    import tkinter as tk
    from tkinter import filedialog

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        return filedialog.askdirectory()
    finally:
        root.destroy()


def pick_folder(dialog_fn=None) -> str | None:
    dialog_fn = dialog_fn or _real_dialog
    selected = dialog_fn()
    return selected or None
```

- [x] **Step 4: Run test to verify it passes**

Run: `.venv/bin/python -m pytest tests/test_folder_picker.py -v`
Expected: both tests `PASS` (the real `_real_dialog` is never exercised by these tests, since both inject `dialog_fn` — it gets a manual check in Task 9).

- [x] **Step 5: Commit**

```bash
git add declutter/ui/folder_picker.py tests/test_folder_picker.py
git commit -m "feat(ui): add native folder picker"
```

---

## Task 6: Judges panel data and copy

**Files:**
- Create: `declutter/ui/render.py`
- Test: `tests/test_render.py`

**Interfaces:**
- Consumes: pass-history entries shaped like `declutter.planner`'s `pass_history` items: `{"pass": int, "metrics": {"score": float, "passes_threshold": bool, ...}, "critic_score": float, "combined_score": float}`.
- Produces: `build_pass_rows(pass_history: list[dict]) -> list[dict]`, each row `{"pass_num": int, "overall_pct": int, "rules_pct": int, "rules_pass": bool, "ai_pct": int, "ai_pass": bool, "agree": bool, "agreement_text": str}`. Also `pending_row(pass_num: int) -> dict` with the same shape but all score fields `None` and `agreement_text=""`. Task 8 uses both to render the propose-plan screen, including not-yet-run tries.

- [x] **Step 1: Write the failing tests**

Create `tests/test_render.py`:

```python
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
```

- [x] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/python -m pytest tests/test_render.py -v`
Expected: `FAIL` with `ModuleNotFoundError: No module named 'declutter.ui.render'`

- [x] **Step 3: Write the implementation**

Create `declutter/ui/render.py`:

```python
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
```

- [x] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/python -m pytest tests/test_render.py -v`
Expected: all 7 tests `PASS`

- [x] **Step 5: Commit**

```bash
git add declutter/ui/render.py tests/test_render.py
git commit -m "feat(ui): add judges-panel scoring and copy logic"
```

---

## Task 7: Theme — CSS and mascot rendering

**Files:**
- Create: `declutter/ui/theme.py`
- Test: `tests/test_theme.py`

**Interfaces:**
- Consumes: pose strings from `declutter.ui.mascot` (`IDLE`, `WORKING`, `FRUSTRATED`, `EXCITED`).
- Produces: `APP_CSS` (str, a full `<style>` block for `st.markdown(APP_CSS, unsafe_allow_html=True)`) and `render_mascot(pose: str) -> str` (an HTML snippet for the Sort-Bot widget in the given pose, for `st.markdown(..., unsafe_allow_html=True)`). Task 8 injects `APP_CSS` once at app start and calls `render_mascot()` on every screen.

- [x] **Step 1: Write the failing tests**

Create `tests/test_theme.py`:

```python
from declutter.ui.mascot import IDLE, WORKING, FRUSTRATED, EXCITED
from declutter.ui.theme import APP_CSS, render_mascot


def test_app_css_contains_key_selectors():
    for selector in [
        ".app-title", ".judges-banner", ".pass-block", ".bender",
        ".pose-idle", ".pose-working", ".pose-frustrated", ".pose-excited",
    ]:
        assert selector in APP_CSS


def test_render_mascot_includes_the_right_pose_class():
    for pose in [IDLE, WORKING, FRUSTRATED, EXCITED]:
        assert f"pose-{pose}" in render_mascot(pose)


def test_frustrated_pose_includes_brow_elements():
    assert "brow" in render_mascot(FRUSTRATED)


def test_other_poses_have_no_brow_elements():
    for pose in [IDLE, WORKING, EXCITED]:
        assert "brow" not in render_mascot(pose)
```

- [x] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/python -m pytest tests/test_theme.py -v`
Expected: `FAIL` with `ModuleNotFoundError: No module named 'declutter.ui.theme'`

- [x] **Step 3: Write the implementation**

Create `declutter/ui/theme.py`:

```python
APP_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Press+Start+2P&family=VT323&display=swap');

div[data-testid="stAppViewContainer"] {
  background: radial-gradient(ellipse at top, #1b1147 0%, #05030f 75%);
}

.app-title { font-family:'Press Start 2P', monospace; font-size:22px; color:#ffd23f; letter-spacing:1px; }
.app-path { font-family:'VT323', monospace; font-size:19px; color:#9fb8c9; }

.section-label { font-family:'Press Start 2P', monospace; font-size:11px; color:#ffd23f; margin:14px 0 10px; letter-spacing:1px; }

.file-row { font-family:'VT323', monospace; color:#7ee8fa; font-size:17px; padding:2px 0; }
.file-row.flagged { color:#5a4fb0; opacity:0.6; }

.judges-banner { font-family:'VT323', monospace; border:1px solid #4b3fa8; border-radius:4px; padding:10px 14px; margin-bottom:14px; font-size:15px; color:#dfeaf0; background:rgba(75,63,168,0.15); }
.judges-banner b { color:#ffd23f; }

.col-header { display:flex; align-items:center; gap:6px; font-size:10px; letter-spacing:1px; margin-bottom:6px; padding-left:24px; font-family:'Press Start 2P', monospace; }
.col-header .ch-label { width:110px; flex-shrink:0; color:#fff; }
.col-header .ch-score { flex:1; text-align:right; padding-right:38px; color:#fff; }

.pass-block { border:1px solid #3a2f8a; border-radius:4px; padding:10px 14px; margin-bottom:10px; }
.pass-block.pending { opacity:0.35; }
.pass-head { display:flex; justify-content:space-between; align-items:baseline; margin-bottom:8px; }
.pass-head .tag { font-family:'Press Start 2P', monospace; font-size:12px; color:#ffd23f; }
.pass-head .tag.active { animation: flick 0.8s step-end infinite; }
.pass-head .overall { font-family:'VT323', monospace; font-size:24px; color:#fff; }

.sub-row { display:flex; align-items:center; gap:6px; font-family:'VT323', monospace; font-size:15px; margin-bottom:5px; }
.judge-mark { width:18px; flex-shrink:0; text-align:center; font-size:15px; }
.judge-mark.yes { color:#5fe37a; }
.judge-mark.no { color:#ff8080; }
.judge-mark.pending { color:#5a4fb0; }
.sub-label { width:110px; flex-shrink:0; color:#fff; font-family:'Press Start 2P', monospace; font-size:8px; }
.sub-bar-track { flex:1; height:9px; background:#1b1147; border:1px solid #4b3fa8; border-radius:3px; overflow:hidden; }
.sub-bar-fill { height:100%; background:linear-gradient(90deg,#7ee8fa,#4bc6d9); }
.sub-bar-fill.ai { background:linear-gradient(90deg,#ff8a00,#ffd23f); }
.sub-val { width:38px; text-align:right; color:#dfeaf0; font-size:14px; }

.agree-line { font-family:'VT323', monospace; margin-top:8px; padding-top:8px; border-top:1px dashed #3a2f8a; font-size:14px; }
.agree-line.yes { color:#5fe37a; }
.agree-line.no { color:#ff8080; }

@keyframes flick { 50% { opacity:0.4; } }

.tree-box { margin-top:18px; border:1px solid #3a2f8a; border-radius:4px; padding:12px 16px; background:rgba(0,0,0,0.2); font-family:'VT323', monospace; font-size:17px; }
.tree-folder { color:#ffd23f; margin-top:6px; }
.tree-file { color:#7ee8fa; padding-left:22px; }

.status-warn, .status-error {
  margin-top:16px; padding:10px 14px; border-radius:4px; font-size:16px; font-family:'VT323', monospace;
  background:rgba(255,68,68,0.15); border:1px solid #ff4444; color:#ff8080;
}

.corner-bot { display:flex; flex-direction:column; align-items:center; gap:6px; }
.bender { width:80px; height:108px; position:relative; transform:scale(0.85); transform-origin:top center; }
.bender .antenna-stem { position:absolute; top:-2px; left:60px; width:4px; height:16px; background:#b8c2cc; transform-origin:bottom; }
.bender .antenna-tip { position:absolute; width:9px; height:9px; background:#ffd23f; border-radius:50%; }
.bender .head { position:absolute; top:6px; left:18px; width:64px; height:46px; background:#c9d2da; border-radius:26px 26px 20px 20px; box-shadow: inset -8px -10px 0 #8b97a3, 0 2px 0 #6b7a87; }
.bender .eyes { position:absolute; top:16px; left:30px; width:42px; height:19px; background:#0a0a0a; border-radius:10px; box-shadow: inset 0 0 0 2px #4a545e; }
.bender .pupil { position:absolute; width:8px; height:8px; background:#7ee8fa; border-radius:50%; box-shadow:0 0 5px #7ee8fa; }
.bender .grille { position:absolute; top:38px; left:34px; width:34px; height:7px; display:flex; gap:2px; }
.bender .grille span { flex:1; background:#5a6672; border-radius:1px; }
.bender .neck { position:absolute; top:50px; left:40px; width:20px; height:8px; background:#8b97a3; }
.bender .body { position:absolute; top:56px; left:10px; width:78px; height:60px; background:#b8c2cc; border-radius:14px; box-shadow: inset -10px 0 0 #8b97a3; }
.bender .chest-light { position:absolute; top:72px; left:40px; width:16px; height:16px; background:#ffd23f; border-radius:50%; box-shadow:0 0 12px #ffd23f, inset -3px -3px 0 #d99e1f; }
.bender .waist { position:absolute; top:114px; left:16px; width:66px; height:9px; background:#6b7a87; border-radius:4px; }
.bender .arm { position:absolute; top:60px; width:13px; height:40px; background:#c9d2da; border-radius:7px; box-shadow: inset -4px 0 0 #8b97a3; }
.bender .foot { position:absolute; top:122px; width:24px; height:13px; background:#8b97a3; border-radius:6px; }
.bender .foot.l { left:12px; } .bender .foot.r { right:12px; }
.bot-caption { font-family:'VT323', monospace; font-size:14px; color:#ffd23f; text-align:center; margin-top:4px; }

@keyframes float { 0%,100% { transform:translateY(0); } 50% { transform:translateY(-5px); } }
@keyframes searchx { 0%,100% { transform:translateX(-3px); } 50% { transform:translateX(3px); } }
@keyframes pulse { 0%,100% { box-shadow:0 0 8px #ffd23f; } 50% { box-shadow:0 0 18px #ffd23f; } }
@keyframes bob { 0%,100% { transform:translateY(0) rotate(-3deg); } 50% { transform:translateY(-10px) rotate(-3deg); } }

.pose-idle .bender { animation: float 2.6s ease-in-out infinite; }
.pose-idle .antenna-stem { transform:rotate(20deg); } .pose-idle .antenna-tip { top:-14px; left:74px; }
.pose-idle .pupil.l { top:23px; left:36px; } .pose-idle .pupil.r { top:23px; left:56px; }
.pose-idle .arm.l { left:-2px; transform:rotate(-8deg); } .pose-idle .arm.r { right:-2px; transform:rotate(8deg); }

.pose-working .bender { animation: float 2.6s ease-in-out infinite; }
.pose-working .antenna-stem { transform:rotate(20deg); animation: pulse 1s ease-in-out infinite; border-radius:50%; }
.pose-working .antenna-tip { top:-14px; left:74px; animation: pulse 1s ease-in-out infinite; }
.pose-working .eyes { animation: searchx 1.2s ease-in-out infinite; }
.pose-working .pupil.l { top:20px; left:34px; } .pose-working .pupil.r { top:26px; left:58px; }
.pose-working .arm.l { left:-2px; transform:rotate(-8deg); } .pose-working .arm.r { right:-2px; transform:rotate(8deg); }

.pose-frustrated .bender { transform:rotate(-4deg); }
.pose-frustrated .antenna-stem { transform:rotate(70deg); top:6px; left:56px; } .pose-frustrated .antenna-tip { top:8px; left:70px; background:#ff4444; box-shadow:0 0 8px #ff4444; }
.pose-frustrated .eyes { top:22px; height:12px; }
.pose-frustrated .pupil { background:#ff4444; box-shadow:0 0 6px #ff4444; }
.pose-frustrated .pupil.l { top:22px; left:37px; } .pose-frustrated .pupil.r { top:22px; left:57px; }
.pose-frustrated .brow { position:absolute; width:16px; height:4px; background:#0a0a0a; border-radius:2px; }
.pose-frustrated .brow.l { top:15px; left:32px; transform:rotate(20deg); }
.pose-frustrated .brow.r { top:15px; left:56px; transform:rotate(-20deg); }
.pose-frustrated .arm.l { left:-2px; top:62px; transform:rotate(-4deg); }
.pose-frustrated .arm.r { right:-2px; top:62px; transform:rotate(4deg); }

.pose-excited .bender { animation: bob 0.6s ease-in-out infinite; }
.pose-excited .antenna-stem { transform:rotate(-10deg); animation: pulse 0.5s ease-in-out infinite; }
.pose-excited .antenna-tip { top:-16px; left:52px; animation: pulse 0.5s ease-in-out infinite; }
.pose-excited .eyes { top:14px; height:22px; }
.pose-excited .pupil.l { top:19px; left:35px; width:10px; height:10px; } .pose-excited .pupil.r { top:19px; left:57px; width:10px; height:10px; }
.pose-excited .arm.l { left:-14px; top:40px; transform:rotate(-50deg); } .pose-excited .arm.r { right:-14px; top:40px; transform:rotate(50deg); }
</style>
"""

_BENDER_HTML = """
<div class="corner-bot">
  <div class="bender pose-{pose}">
    <div class="antenna-stem"></div><div class="antenna-tip"></div>
    <div class="head"></div><div class="eyes"></div>
    {brow_html}
    <div class="pupil l"></div><div class="pupil r"></div>
    <div class="grille"><span></span><span></span><span></span><span></span><span></span><span></span></div>
    <div class="neck"></div><div class="arm l"></div><div class="arm r"></div>
    <div class="body"></div><div class="chest-light"></div><div class="waist"></div>
    <div class="foot l"></div><div class="foot r"></div>
  </div>
  <div class="bot-caption">{caption}</div>
</div>
"""

_BROW_HTML = '<div class="brow l"></div><div class="brow r"></div>'

_CAPTIONS = {
    "idle": "READY",
    "working": "WORKING...",
    "frustrated": "NOT GOOD ENOUGH",
    "excited": "DONE!",
}


def render_mascot(pose: str) -> str:
    brow_html = _BROW_HTML if pose == "frustrated" else ""
    caption = _CAPTIONS.get(pose, "")
    return _BENDER_HTML.format(pose=pose, brow_html=brow_html, caption=caption)
```

- [x] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/python -m pytest tests/test_theme.py -v`
Expected: all 4 tests `PASS`

- [x] **Step 5: Commit**

```bash
git add declutter/ui/theme.py tests/test_theme.py
git commit -m "feat(ui): add Starfield Shooter theme and Sort-Bot rendering"
```

---

## Task 8: Wire up the Streamlit app

**Files:**
- Create: `declutter/ui/app.py`
- Create: `streamlit_app.py` (repo root — Streamlit's conventional entry point)

**Interfaces:**
- Consumes: `declutter.scanner.scan`, `declutter.categorizer.propose_plan`, `declutter.critic.score_plan`, `declutter.planner.run` (with `on_pass`), `declutter.metrics.compute_metrics`, `declutter.executor.apply_plan`/`undo`; `declutter.ui.session.new_session_paths`; `declutter.ui.mascot.mascot_pose_for` and status constants; `declutter.ui.folder_picker.pick_folder`; `declutter.ui.render.build_pass_rows`/`pending_row`; `declutter.ui.theme.APP_CSS`/`render_mascot`.
- Produces: `main()` — the Streamlit page entry point, called by `streamlit_app.py`.

This task has no automated tests — Streamlit's own rendering isn't meaningfully unit-testable, and every function it calls was already tested in Tasks 2–7. Task 9 is the manual verification step for this task.

**Design note on judge explainers:** the approved spec calls for a "?" info button per judge using `st.popover()`. A native `st.popover()` can't be embedded inside an HTML string, and the explainer text is identical on every try, so this implementation renders exactly two popovers once (per judge type, not per try-block) near the column header, instead of repeating one per row per try. `# ponytail: one static explainer per judge type instead of a popover per try-row; upgrade to per-row popovers only if a future need for per-try-specific explanations shows up.`

- [x] **Step 1: Write `declutter/ui/app.py`**

```python
import json
from pathlib import Path

import anthropic
import streamlit as st

from declutter import categorizer, critic, executor, metrics, planner, scanner
from declutter.ui import mascot, render, session
from declutter.ui.folder_picker import pick_folder
from declutter.ui.theme import APP_CSS, render_mascot

DEFAULT_MODEL = "claude-sonnet-5"
MAX_PASSES = 3


def _init_state():
    defaults = {
        "screen": 1,
        "directory": None,
        "manifest": None,
        "session_paths": None,
        "planner_result": None,
        "status": mascot.STATUS_IDLE,
        "api_error": None,
        "applied": False,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _make_client():
    return anthropic.Anthropic()


def _title():
    st.markdown('<div class="app-title">THE FILE SORTER</div>', unsafe_allow_html=True)


def _screen_folder_picker():
    _title()
    st.markdown(render_mascot(mascot.mascot_pose_for(st.session_state.status)),
                unsafe_allow_html=True)
    if st.button("CHOOSE A FOLDER"):
        chosen = pick_folder()
        if chosen:
            st.session_state.directory = chosen
            st.session_state.manifest = scanner.scan(chosen)
            st.session_state.session_paths = session.new_session_paths()
            st.session_state.screen = 2
            st.rerun()


def _screen_scan_results():
    manifest = st.session_state.manifest
    eligible = [m for m in manifest if not m["manual_only"]]
    flagged = [m for m in manifest if m["manual_only"]]

    _title()
    st.markdown(
        f'<div class="app-path">&#128193; {st.session_state.directory} '
        f'&#8226; {len(manifest)} files</div>',
        unsafe_allow_html=True,
    )
    st.markdown(render_mascot(mascot.mascot_pose_for(st.session_state.status)),
                unsafe_allow_html=True)

    st.markdown('<div class="section-label">ELIGIBLE FILES</div>', unsafe_allow_html=True)
    for item in eligible:
        st.markdown(f'<div class="file-row">{item["name"]}</div>', unsafe_allow_html=True)

    if flagged:
        st.markdown('<div class="section-label">FLAGGED FOR REVIEW</div>', unsafe_allow_html=True)
        for item in flagged:
            st.markdown(f'<div class="file-row flagged">{item["name"]}</div>',
                        unsafe_allow_html=True)

    if st.button("PROPOSE PLAN"):
        st.session_state.screen = 3
        st.rerun()


def _judge_row_html(label: str, pct, passed) -> str:
    if pct is None:
        mark_class, mark_char, pct_text, fill = "pending", "&#8226;", "-", 0
    else:
        mark_class = "yes" if passed else "no"
        mark_char = "&#10003;" if passed else "&#10008;"
        pct_text = f"{pct}%"
        fill = pct
    fill_class = "sub-bar-fill ai" if "AI" in label else "sub-bar-fill"
    return (
        f'<div class="sub-row"><span class="judge-mark {mark_class}">{mark_char}</span>'
        f'<span class="sub-label">{label}</span>'
        f'<div class="sub-bar-track"><div class="{fill_class}" style="width:{fill}%"></div></div>'
        f'<span class="sub-val">{pct_text}</span></div>'
    )


def _render_pass_rows(container, rows, in_progress: bool):
    html = []
    for pass_num in range(1, MAX_PASSES + 1):
        row = next((r for r in rows if r["pass_num"] == pass_num), None)
        if row is None:
            row = render.pending_row(pass_num)
            block_class = "pass-block pending"
            overall = "-"
            tag_class = "tag"
        else:
            block_class = "pass-block"
            overall = f'{row["overall_pct"]}%'
            is_latest = pass_num == len(rows)
            tag_class = "tag active" if (in_progress and is_latest) else "tag"

        html.append(f'<div class="{block_class}">')
        html.append(f'<div class="pass-head"><span class="{tag_class}">TRY {pass_num}</span>'
                     f'<span class="overall">{overall}</span></div>')
        html.append(_judge_row_html("Judge 1: Rules", row["rules_pct"], row["rules_pass"]))
        html.append(_judge_row_html("Judge 2: AI", row["ai_pct"], row["ai_pass"]))
        if row["agree"] is not None:
            agree_class = "yes" if row["agree"] else "no"
            html.append(f'<div class="agree-line {agree_class}">{row["agreement_text"]}</div>')
        html.append("</div>")
    container.markdown("".join(html), unsafe_allow_html=True)


def _judges_header():
    st.markdown(
        '<div class="col-header"><span class="ch-label">JUDGE</span>'
        '<span class="ch-score">QUALITY SCORE</span></div>',
        unsafe_allow_html=True,
    )
    col1, col2 = st.columns(2)
    with col1:
        with st.popover("? Judge 1: Rules"):
            st.write(
                "Plain code, no AI, no opinions. It counts things: is one folder "
                "eating everything, are there too many or too few folders, is "
                "anything buried too deep, do two files collide on the same name."
            )
    with col2:
        with st.popover("? Judge 2: AI"):
            st.write(
                "A second, separate Claude call judges the plan on its own. It "
                "never sees the first AI's reasoning, just the raw result."
            )


def _render_tree(plan: list[dict]) -> str:
    by_folder: dict[str, list[str]] = {}
    for item in plan:
        by_folder.setdefault(item["dest_folder"], []).append(Path(item["src_path"]).name)
    html = ['<div class="tree-box"><div class="section-label" '
            'style="margin-bottom:4px">PROPOSED PLAN</div>']
    for folder in sorted(by_folder):
        html.append(f'<div class="tree-folder">&#128193; {folder}/</div>')
        for name in sorted(by_folder[folder]):
            html.append(f'<div class="tree-file">{name}</div>')
    html.append("</div>")
    return "".join(html)


def _run_propose_plan(pass_container, mascot_container):
    manifest = [m for m in st.session_state.manifest if not m["manual_only"]]
    client = _make_client()

    def categorize_fn(mf, prior_feedback=None):
        return categorizer.propose_plan(mf, client, model=DEFAULT_MODEL,
                                         prior_feedback=prior_feedback)

    def critique_fn(mf, plan):
        return critic.score_plan(mf, plan, client, model=DEFAULT_MODEL)

    rows_so_far = []

    def on_pass(pass_data):
        rows_so_far.append(render.build_pass_rows([pass_data])[0])
        _render_pass_rows(pass_container, rows_so_far, in_progress=True)

    st.session_state.status = mascot.STATUS_PROPOSING
    mascot_container.markdown(render_mascot(mascot.mascot_pose_for(st.session_state.status)),
                               unsafe_allow_html=True)

    try:
        result = planner.run(manifest, categorize_fn, critique_fn, metrics.compute_metrics,
                              max_passes=MAX_PASSES, on_pass=on_pass)
    except Exception as exc:
        st.session_state.api_error = str(exc)
        st.session_state.status = mascot.STATUS_IDLE
        return

    paths = st.session_state.session_paths
    paths["plan_path"].write_text(json.dumps({
        "plan": result.plan,
        "metrics": result.metrics,
        "critic_score": result.critic_score,
        "passes": result.passes,
        "converged": result.converged,
    }, indent=2))

    st.session_state.planner_result = result
    st.session_state.api_error = None
    st.session_state.status = (
        mascot.STATUS_CONVERGED if result.converged else mascot.STATUS_NON_CONVERGED
    )
    mascot_container.markdown(render_mascot(mascot.mascot_pose_for(st.session_state.status)),
                               unsafe_allow_html=True)


def _screen_propose_plan():
    _title()
    mascot_container = st.empty()
    mascot_container.markdown(render_mascot(mascot.mascot_pose_for(st.session_state.status)),
                               unsafe_allow_html=True)

    st.markdown(
        '<div class="judges-banner"><b>Two judges check every try.</b> They never see '
        "each other's work. Both have to say yes before we call a plan done. The numbers "
        "below are <b>quality scores out of 100</b>, not confidence &#8212; how good each "
        "judge thinks the plan is, not how sure they are.</div>",
        unsafe_allow_html=True,
    )
    _judges_header()

    pass_container = st.empty()
    _render_pass_rows(pass_container, [], in_progress=True)

    if st.session_state.planner_result is None and st.session_state.api_error is None:
        if st.button("PROPOSE PLAN", key="run_propose"):
            _run_propose_plan(pass_container, mascot_container)
            st.rerun()
        return

    if st.session_state.api_error:
        st.markdown(
            f'<div class="status-error">Couldn\'t reach Claude: {st.session_state.api_error}. '
            "Check your connection or API key.</div>",
            unsafe_allow_html=True,
        )
        if st.button("RETRY"):
            st.session_state.api_error = None
            st.rerun()
        return

    result = st.session_state.planner_result
    rows = render.build_pass_rows(result.pass_history)
    _render_pass_rows(pass_container, rows, in_progress=False)

    if not result.converged:
        st.markdown(
            '<div class="status-warn">Didn\'t fully agree after 3 tries &#8212; '
            "review carefully before applying.</div>",
            unsafe_allow_html=True,
        )

    st.markdown(_render_tree(result.plan), unsafe_allow_html=True)

    if st.button("APPLY"):
        st.session_state.screen = 4
        st.rerun()


def _screen_apply():
    _title()
    st.markdown(render_mascot(mascot.mascot_pose_for(st.session_state.status)),
                unsafe_allow_html=True)

    result = st.session_state.planner_result
    paths = st.session_state.session_paths

    if not st.session_state.applied:
        executor.apply_plan(result.plan, st.session_state.directory, paths["undo_log_path"])
        st.session_state.applied = True
        st.session_state.status = mascot.STATUS_APPLIED
        st.rerun()

    st.markdown('<div class="section-label">DONE</div>', unsafe_allow_html=True)
    st.write("Files moved.")

    if st.button("UNDO"):
        executor.undo(paths["undo_log_path"])
        st.session_state.applied = False
        st.session_state.status = mascot.STATUS_IDLE
        st.session_state.screen = 1
        st.session_state.directory = None
        st.session_state.manifest = None
        st.session_state.planner_result = None
        st.rerun()


def main():
    st.set_page_config(page_title="The File Sorter", page_icon="\U0001F47E")
    st.markdown(APP_CSS, unsafe_allow_html=True)
    _init_state()

    screens = {
        1: _screen_folder_picker,
        2: _screen_scan_results,
        3: _screen_propose_plan,
        4: _screen_apply,
    }
    screens[st.session_state.screen]()
```

- [x] **Step 2: Write the entry point**

Create `streamlit_app.py` at the repo root:

```python
from declutter.ui.app import main

main()
```

- [x] **Step 3: Verify the module imports cleanly**

Run: `.venv/bin/python -c "import declutter.ui.app; print('OK')"`
Expected: prints `OK` with no import errors (this catches typos/syntax errors before the manual smoke test in Task 9).

- [x] **Step 4: Commit**

```bash
git add declutter/ui/app.py streamlit_app.py
git commit -m "feat(ui): wire up the 4-screen Streamlit app"
```

---

## Task 9: Manual smoke test

**Files:** none (verification only)

This mirrors Task 13 of the CLI build: mocked tests can't catch real-API response-shape surprises or real-filesystem/GUI behavior, so this is a live, attended run before calling the frontend done.

- [ ] **Step 1: Run the full automated suite**

Run: `.venv/bin/python -m pytest -v`
Expected: every test passes, no failures (70 pre-existing CLI tests + all new tests from Tasks 2–7).

- [ ] **Step 2: Generate a fresh synthetic messy folder**

Run:
```bash
.venv/bin/python -c "
from declutter.fixture_generator import generate_fixture
generate_fixture('/tmp/declutter_ui_smoke_test', mess_level='medium', seed=1)
print('fixture ready at /tmp/declutter_ui_smoke_test')
"
```
Expected: prints `fixture ready at /tmp/declutter_ui_smoke_test`, and the folder contains ~40 files (medium mess level).

- [ ] **Step 3: Launch the app with a real API key**

Run: `.venv/bin/streamlit run streamlit_app.py`
Expected: opens a browser tab showing "THE FILE SORTER" in the Starfield Shooter theme with Sort-Bot idle in the corner.

- [ ] **Step 4: Walk the full flow and confirm each screen**

- Click "CHOOSE A FOLDER", pick `/tmp/declutter_ui_smoke_test` in the native dialog → confirm it advances to the scan screen automatically.
- Confirm the scan screen shows eligible files normally and any flagged files greyed out in their own section (the `medium` fixture may or may not include sensitive-named files — either is fine).
- Click "PROPOSE PLAN" → confirm Sort-Bot switches to the Working pose (pulsing antenna, darting eyes) and the pass blocks fill in live, one at a time, as real Claude calls complete (this will take a real amount of time — each pass is a real API round-trip).
- Confirm each completed pass shows both judge rows with ✓/✗ marks, percentages, and an agree/disagree line matching what Task 6's tests validated.
- Click both "? Judge 1: Rules" and "? Judge 2: AI" popovers near the top and confirm the explainer text appears.
- If the plan converges: confirm Sort-Bot switches to Idle, the proposed folder tree renders, and no warning banner shows.
- If the plan does *not* converge after 3 tries: confirm Sort-Bot switches to Frustrated (angry brows, red eyes, arms down) and the "Didn't fully agree after 3 tries" banner shows, and confirm Apply is still clickable.
- Click "APPLY" → confirm Sort-Bot switches to Excited, the success message shows, and check `/tmp/declutter_ui_smoke_test` on disk to confirm files actually moved into the proposed folders.
- Click "UNDO" → confirm the app returns to Screen 1 and check `/tmp/declutter_ui_smoke_test` on disk to confirm every file is back in its original flat location.

- [ ] **Step 5: Fix anything that breaks**

If any step above fails (a real API response shape surprise, a Streamlit rendering quirk, a path bug), fix it directly in the relevant `declutter/ui/*.py` file, add a regression test if the bug is in a tested module (Tasks 2–7's modules), and re-run Step 1 and the specific manual step that failed before continuing.

- [ ] **Step 6: Clean up and commit**

```bash
rm -rf /tmp/declutter_ui_smoke_test
git status
```
If Step 5 produced any fixes, commit them now with a message describing the real bug found (mirroring how Task 13 of the CLI build documented its `ThinkingBlock` fix). If nothing needed fixing, there's nothing to commit — the smoke test itself isn't a code change.

- [ ] **Step 7: Update the wiki**

Update `wiki/pages/tools/desktop-declutter-agent.md`'s "Video Track" section: mark the frontend as built and tested, and note it's now ready for step 4 (the filming sandbox account) per the plan already recorded there.
