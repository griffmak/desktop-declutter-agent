# Desktop Declutter Agent — Frontend Fixes & Screen 1 Redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix two real bugs found during Task 9's manual smoke test of the Streamlit frontend (a folder-picker crash and a dead pose-animation CSS selector), and implement the approved Screen 1 visual redesign — a big "video game loading screen" composition with real pixel-art sprites, replacing the current cramped inline layout. Screens 2–4 stay as they are today.

**Architecture:** Three independent fixes land as separate tasks (folder-picker subprocess fix, CSS selector fix), followed by three additive tasks that build the Screen 1 redesign (sprite assets + data-URI helper, hero CSS + hero mascot rendering, wiring into `app.py` with per-screen width control), finishing with a manual smoke test of everything together. No existing screen 2/3/4 behavior changes except the global `layout="wide"` page-config switch, which is explicitly counteracted with CSS so those screens keep their current visual width.

**Tech Stack:** Same as the existing frontend — Streamlit, stdlib only (`subprocess`, `base64`, `pathlib`). No new dependencies. Sprite art comes from a local pixel-art pack (`~/Downloads/Space Pixels.zip`, confirmed free/licensed by the project owner) copied into the repo as real asset files.

## Global Constraints

- No new pip dependencies — `subprocess`, `base64`, `pathlib` are all stdlib.
- Sprite PNGs live in the repo at `declutter/ui/assets/` and are committed as real binary files (small — each sprite is under 3KB).
- Screens 2, 3, and 4 must look the same as they do today after this plan — only Screen 1 changes visually. The global `layout="wide"` switch (needed for Screen 1's full-bleed composition) must not visually widen screens 2–4.
- `app.py`'s only automated verification is the existing "imports cleanly" check — Streamlit rendering isn't meaningfully unit-testable, same precedent as Task 8 of the original frontend plan.
- Every task that touches a previously-tested module (`folder_picker.py`, `theme.py`) must keep all of its existing tests passing unchanged.

---

## Task 1: Fix dead pose-animation CSS selectors

**Files:**
- Modify: `declutter/ui/theme.py`
- Test: `tests/test_theme.py`

**Interfaces:**
- Produces: no change to any function signature — `APP_CSS` and `render_mascot()` keep the same public shape. Only the CSS *content* of `APP_CSS` changes.

**Background:** `_BENDER_HTML`'s markup puts the pose class and `bender` class on the *same* element (`<div class="bender pose-{pose}">`), but `APP_CSS` currently targets pose-driven container animations with a descendant-combinator selector (`.pose-idle .bender`), which requires `.bender` to be a *child* of `.pose-idle` — it never matches this markup. Result: the float (idle/working), bob (excited), and static tilt (frustrated) effects on the robot's whole body currently never apply; only the sub-element rules (antenna, eyes, arms, brow — genuine descendants) work. Fix: use a compound selector (`.bender.pose-idle`, no space) so it targets the same element the classes are actually on. While in there, switch the base `.bender` rule and the frustrated tilt from the `transform` shorthand to the individual `scale`/`rotate` CSS properties — this is required groundwork for Task 5 (the hero-mascot scale override) since a hero-specific `scale` and a pose-specific `rotate` need to compose together instead of one overwriting the other via the `transform` shorthand.

- [ ] **Step 1: Write the failing test**

Add to `tests/test_theme.py`:

```python
def test_pose_container_selectors_target_the_combined_class_element():
    # _BENDER_HTML puts pose and bender on the same element
    # (class="bender pose-idle"), so the selector must be a compound
    # selector (no space), not a descendant combinator.
    for pose in ["idle", "working", "frustrated", "excited"]:
        assert f".bender.pose-{pose}" in APP_CSS
        assert f".pose-{pose} .bender" not in APP_CSS


def test_bender_base_rule_uses_individual_scale_property():
    assert "scale:0.85" in APP_CSS.replace(" ", "")
    assert "transform:scale(0.85)" not in APP_CSS.replace(" ", "")


def test_frustrated_tilt_uses_individual_rotate_property():
    assert ".bender.pose-frustrated{rotate:-4deg;}" in APP_CSS.replace(" ", "").replace("\n", "")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/bin/python -m pytest tests/test_theme.py -v -k "pose_container or scale_property or tilt_uses"`
Expected: `FAIL` — the compound-selector strings aren't present yet (current file has the old descendant-combinator form).

- [ ] **Step 3: Fix the CSS**

In `declutter/ui/theme.py`, change line 58 from:

```css
.bender { width:80px; height:108px; position:relative; transform:scale(0.85); transform-origin:top center; }
```

to:

```css
.bender { width:80px; height:108px; position:relative; scale:0.85; transform-origin:top center; }
```

Change line 80 from:

```css
.pose-idle .bender { animation: float 2.6s ease-in-out infinite; }
```

to:

```css
.bender.pose-idle { animation: float 2.6s ease-in-out infinite; }
```

Change line 85 from:

```css
.pose-working .bender { animation: float 2.6s ease-in-out infinite; }
```

to:

```css
.bender.pose-working { animation: float 2.6s ease-in-out infinite; }
```

Change line 92 from:

```css
.pose-frustrated .bender { transform:rotate(-4deg); }
```

to:

```css
.bender.pose-frustrated { rotate:-4deg; }
```

Change line 103 from:

```css
.pose-excited .bender { animation: bob 0.6s ease-in-out infinite; }
```

to:

```css
.bender.pose-excited { animation: bob 0.6s ease-in-out infinite; }
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/python -m pytest tests/test_theme.py -v`
Expected: all tests `PASS`, including the 3 new ones and the 5 pre-existing ones (8 total).

- [ ] **Step 5: Run the full suite to confirm no regressions**

Run: `.venv/bin/python -m pytest -v`
Expected: all 98 tests pass (95 pre-existing + 3 new).

- [ ] **Step 6: Commit**

```bash
git add declutter/ui/theme.py tests/test_theme.py
git commit -m "fix(ui): pose container animations never applied due to selector mismatch"
```

---

## Task 2: Fix the folder-picker macOS threading crash

**Files:**
- Modify: `declutter/ui/folder_picker.py`
- Test: `tests/test_folder_picker.py`

**Interfaces:**
- Consumes: nothing new.
- Produces: `pick_folder(dialog_fn=None) -> str | None` — **unchanged public signature**, same behavior for callers (Task 8's `app.py` calls `pick_folder()` with no arguments and needs no changes). Internally, `_real_dialog()` is rewritten to spawn a subprocess instead of calling `tkinter.Tk()` in-process, and gains a `run_fn` injection point (mirroring the existing `dialog_fn` pattern) so it's testable without actually opening a dialog or spawning a real subprocess.

**Background:** `tkinter.Tk()` must be created on the main OS thread — macOS's Cocoa/AppKit enforces this at the Objective-C runtime level. Streamlit runs button callbacks (including `pick_folder()`) on a worker thread, so the current `_real_dialog()` crashes the entire Python process with an uncatchable native exception (`NSInternalInconsistencyException: NSWindow should only be instantiated on the main thread!`) the instant "CHOOSE A FOLDER" is clicked — confirmed by reproducing it live in a real Terminal session, not just in a detached/background one. Fix, validated via an isolated reproduction script before this plan was written: spawn the tkinter dialog in its own subprocess, which gets a real main thread of its own.

- [ ] **Step 1: Write the failing tests**

Replace the full contents of `tests/test_folder_picker.py` with:

```python
from declutter.ui.folder_picker import pick_folder, _real_dialog


def test_returns_path_when_a_folder_is_chosen():
    assert pick_folder(dialog_fn=lambda: "/Users/x/Desktop") == "/Users/x/Desktop"


def test_returns_none_when_dialog_is_cancelled():
    assert pick_folder(dialog_fn=lambda: "") is None


def test_real_dialog_runs_the_picker_in_a_subprocess():
    calls = []

    class FakeResult:
        stdout = "/Users/x/Documents\n"

    def fake_run(cmd, capture_output, text):
        calls.append(cmd)
        return FakeResult()

    result = _real_dialog(run_fn=fake_run)

    assert result == "/Users/x/Documents"
    assert len(calls) == 1
    # first arg is the interpreter, must not call tkinter in *this* process
    assert calls[0][0] == __import__("sys").executable
    assert "tkinter" in calls[0][2]


def test_real_dialog_returns_empty_string_when_subprocess_prints_nothing():
    class FakeResult:
        stdout = "\n"

    result = _real_dialog(run_fn=lambda cmd, capture_output, text: FakeResult())

    assert result == ""
```

- [ ] **Step 2: Run tests to verify the new ones fail**

Run: `.venv/bin/python -m pytest tests/test_folder_picker.py -v -k real_dialog`
Expected: `FAIL` — `ImportError: cannot import name '_real_dialog'` is already importable today, but it takes no `run_fn` argument yet, so this will fail with `TypeError: _real_dialog() got an unexpected keyword argument 'run_fn'`.

- [ ] **Step 3: Rewrite the implementation**

Replace the full contents of `declutter/ui/folder_picker.py`:

```python
import subprocess
import sys

_DIALOG_SCRIPT = (
    "import tkinter as tk\n"
    "from tkinter import filedialog\n"
    "root = tk.Tk()\n"
    "root.withdraw()\n"
    "root.attributes('-topmost', True)\n"
    "print(filedialog.askdirectory())\n"
    "root.destroy()\n"
)


def _real_dialog(run_fn=subprocess.run) -> str:
    result = run_fn([sys.executable, "-c", _DIALOG_SCRIPT], capture_output=True, text=True)
    return result.stdout.strip()


def pick_folder(dialog_fn=None) -> str | None:
    dialog_fn = dialog_fn or _real_dialog
    selected = dialog_fn()
    return selected or None
```

**Why a subprocess, not a thread-safety workaround:** macOS's main-thread requirement for `NSWindow` creation is enforced by the OS itself, not something Python-level locking can work around — the only way to give `tkinter.Tk()` a legal main thread is to give it a whole new process.

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/python -m pytest tests/test_folder_picker.py -v`
Expected: all 4 tests `PASS`.

- [ ] **Step 5: Run the full suite to confirm no regressions**

Run: `.venv/bin/python -m pytest -v`
Expected: all 100 tests pass (98 from Task 1 + 2 new here, since 2 old tests were kept as-is and 2 new ones added).

- [ ] **Step 6: Commit**

```bash
git add declutter/ui/folder_picker.py tests/test_folder_picker.py
git commit -m "fix(ui): run the native folder dialog in a subprocess to avoid a macOS main-thread crash"
```

---

## Task 3: Sprite assets and data-URI embedding

**Files:**
- Create: `declutter/ui/assets/sprite-ufo.png`
- Create: `declutter/ui/assets/sprite-smallufo.png`
- Create: `declutter/ui/assets/sprite-redship.png`
- Create: `declutter/ui/assets/sprite-drone.png`
- Create: `declutter/ui/assets/sprite-boss.png`
- Create: `declutter/ui/assets/sprite-fighter1.png`
- Create: `declutter/ui/assets/sprite-gbship.png`
- Create: `declutter/ui/assets/sprite-falcon.png`
- Create: `declutter/ui/assets/sprite-seedship.png`
- Create: `declutter/ui/sprites.py`
- Test: `tests/test_sprites.py`

**Interfaces:**
- Produces: `HERO_SPRITES: list[dict]` — one dict per sprite with keys `filename`, `top_pct`, `left_pct`, `size_px`, `animation`, `duration_s`, `opacity`. `sprite_data_uri(filename: str) -> str` — reads a PNG from `declutter/ui/assets/` and returns a `data:image/png;base64,...` URI string. `render_hero_sprites() -> str` — builds the full `<img class="sprite" ...>` HTML for all 9 sprites in `HERO_SPRITES`, for Task 5's hero background to embed via `st.markdown(..., unsafe_allow_html=True)`.

Embedding as base64 data URIs (rather than Streamlit's static-file-serving feature) keeps this self-contained — no `.streamlit/config.toml` changes, no dependency on a feature that needs to be explicitly enabled, works identically in any deployment context. Each sprite is a few KB, so the inlined HTML stays small.

- [ ] **Step 1: Copy the sprite files into the repo**

Extract the source pack and copy the 9 chosen sprites (already hand-picked and visually validated during the brainstorm session):

```bash
mkdir -p /tmp/space_pixels_src
unzip -o -q "/Users/griffinmaklansky/Downloads/Space Pixels.zip" -d /tmp/space_pixels_src
mkdir -p declutter/ui/assets
SRC="/tmp/space_pixels_src/Space Pixels"
cp "$SRC/Alien Ships/BigAlienShip.png" declutter/ui/assets/sprite-ufo.png
cp "$SRC/Alien Ships/AlienShip6.png" declutter/ui/assets/sprite-smallufo.png
cp "$SRC/Enemy Ships 1/RedDriftShip1.png" declutter/ui/assets/sprite-redship.png
cp "$SRC/Drone/drone1.png" declutter/ui/assets/sprite-drone.png
cp "$SRC/Enemy Ships 2/SB_Boss1.png" declutter/ui/assets/sprite-boss.png
cp "$SRC/Ships/PlayerShip5.png" declutter/ui/assets/sprite-fighter1.png
cp "$SRC/GameBoy Ships/GB_Ship2.png" declutter/ui/assets/sprite-gbship.png
cp "$SRC/Enemy Ships 1/RDFalcon.png" declutter/ui/assets/sprite-falcon.png
cp "$SRC/Alien Ships/AlienSeedShip.png" declutter/ui/assets/sprite-seedship.png
ls -la declutter/ui/assets/
```

Expected: 9 PNG files listed, each well under 5KB.

- [ ] **Step 2: Write the failing tests**

Create `tests/test_sprites.py`:

```python
import base64

from declutter.ui.sprites import HERO_SPRITES, sprite_data_uri, render_hero_sprites


def test_hero_sprites_has_nine_entries_with_required_keys():
    assert len(HERO_SPRITES) == 9
    required = {"filename", "top_pct", "left_pct", "size_px", "animation", "duration_s", "opacity"}
    for sprite in HERO_SPRITES:
        assert required.issubset(sprite.keys())


def test_sprite_data_uri_returns_valid_base64_png():
    uri = sprite_data_uri("sprite-ufo.png")
    assert uri.startswith("data:image/png;base64,")
    encoded = uri.removeprefix("data:image/png;base64,")
    decoded = base64.b64decode(encoded)
    assert decoded[:8] == b"\x89PNG\r\n\x1a\n"  # PNG magic bytes


def test_render_hero_sprites_includes_all_nine_images():
    html = render_hero_sprites()
    for sprite in HERO_SPRITES:
        assert f'data-sprite="{sprite["filename"]}"' in html
    assert html.count('class="sprite"') == 9
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `.venv/bin/python -m pytest tests/test_sprites.py -v`
Expected: `FAIL` with `ModuleNotFoundError: No module named 'declutter.ui.sprites'`

- [ ] **Step 4: Write the implementation**

Create `declutter/ui/sprites.py`:

```python
import base64
from pathlib import Path

_ASSETS_DIR = Path(__file__).parent / "assets"

HERO_SPRITES = [
    {"filename": "sprite-ufo.png", "top_pct": 6, "left_pct": 6, "size_px": 60,
     "animation": "driftA", "duration_s": 6, "opacity": 0.85},
    {"filename": "sprite-smallufo.png", "top_pct": 44, "left_pct": 44, "size_px": 58,
     "animation": "driftB", "duration_s": 5, "opacity": 0.8},
    {"filename": "sprite-redship.png", "top_pct": 10, "left_pct": 80, "size_px": 42,
     "animation": "driftB", "duration_s": 7, "opacity": 0.75},
    {"filename": "sprite-drone.png", "top_pct": 75, "left_pct": 72, "size_px": 30,
     "animation": "spin-slow", "duration_s": 12, "opacity": 0.6},
    {"filename": "sprite-boss.png", "top_pct": 2, "left_pct": 38, "size_px": 44,
     "animation": "driftC", "duration_s": 8, "opacity": 0.55},
    {"filename": "sprite-fighter1.png", "top_pct": 38, "left_pct": 2, "size_px": 34,
     "animation": "driftA", "duration_s": 5.5, "opacity": 0.65},
    {"filename": "sprite-gbship.png", "top_pct": 88, "left_pct": 52, "size_px": 30,
     "animation": "driftB", "duration_s": 6.5, "opacity": 0.6},
    {"filename": "sprite-falcon.png", "top_pct": 42, "left_pct": 90, "size_px": 36,
     "animation": "driftC", "duration_s": 7.5, "opacity": 0.7},
    {"filename": "sprite-seedship.png", "top_pct": 78, "left_pct": 22, "size_px": 38,
     "animation": "driftA", "duration_s": 9, "opacity": 0.55},
]


def sprite_data_uri(filename: str) -> str:
    data = (_ASSETS_DIR / filename).read_bytes()
    encoded = base64.b64encode(data).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def render_hero_sprites() -> str:
    tags = []
    for sprite in HERO_SPRITES:
        anim = "linear" if sprite["animation"] == "spin-slow" else "ease-in-out alternate"
        tags.append(
            f'<img class="sprite" data-sprite="{sprite["filename"]}" '
            f'src="{sprite_data_uri(sprite["filename"])}" '
            f'style="top:{sprite["top_pct"]}%; left:{sprite["left_pct"]}%; '
            f'width:{sprite["size_px"]}px; height:{sprite["size_px"]}px; '
            f'opacity:{sprite["opacity"]}; '
            f'animation: {sprite["animation"]} {sprite["duration_s"]}s {anim} infinite;">'
        )
    return "".join(tags)
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `.venv/bin/python -m pytest tests/test_sprites.py -v`
Expected: all 3 tests `PASS`.

- [ ] **Step 6: Run the full suite to confirm no regressions**

Run: `.venv/bin/python -m pytest -v`
Expected: all 103 tests pass (100 from Task 2 + 3 new).

- [ ] **Step 7: Commit**

```bash
git add declutter/ui/assets/ declutter/ui/sprites.py tests/test_sprites.py
git commit -m "feat(ui): add space-pixel sprite assets and data-URI embedding helper"
```

---

## Task 4: Hero CSS and hero mascot rendering

**Files:**
- Modify: `declutter/ui/theme.py`
- Test: `tests/test_theme.py`

**Interfaces:**
- Consumes: `declutter.ui.sprites.render_hero_sprites` (Task 3).
- Produces: `HERO_CSS` (str, a `<style>` block, additive to the existing `APP_CSS`) and `render_hero_stage(pose: str) -> str` — builds the full Screen 1 hero section (starfield, twinkles, sprites, big title/subtext/button placeholders are left to `app.py` since that's where the actual button widget and click handling live; this function returns the background layer + the hero-scaled mascot, matching the approved brainstorm mockup's `.gala-frame` structure). `render_mascot(pose: str, hero: bool = False) -> str` — existing function gains an optional `hero` parameter; `hero=False` (the default) is byte-for-byte identical to today's output, so this is backward-compatible for screens 2–4.

- [ ] **Step 1: Write the failing tests**

Add to `tests/test_theme.py`:

```python
from declutter.ui.mascot import IDLE
from declutter.ui.theme import HERO_CSS, render_hero_stage


def test_hero_css_contains_key_selectors():
    for selector in [
        ".hero-frame", ".hero-stage", ".hero-bot", ".hero-title", ".hero-sub",
        ".hero-btn", ".hero-stars", ".hero-twinkle",
    ]:
        assert selector in HERO_CSS


def test_hero_bot_scale_does_not_use_transform_shorthand():
    # must compose with the individual `scale`/`rotate` properties from
    # Task 1's fix instead of fighting them via the `transform` shorthand
    assert "transform:" not in HERO_CSS.replace(" ", "").split(".hero-bot")[1].split("}")[0]


def test_render_mascot_hero_flag_defaults_to_corner_bot():
    from declutter.ui.theme import render_mascot
    assert "corner-bot" in render_mascot(IDLE)
    assert "hero-bot" not in render_mascot(IDLE)


def test_render_mascot_hero_true_uses_hero_bot_wrapper():
    from declutter.ui.theme import render_mascot
    assert "hero-bot" in render_mascot(IDLE, hero=True)
    assert "corner-bot" not in render_mascot(IDLE, hero=True)


def test_render_hero_stage_includes_starfield_sprites_and_mascot():
    html = render_hero_stage(IDLE)
    assert "hero-stars" in html
    assert "hero-twinkle" in html
    assert "sprite-ufo.png" in html  # from render_hero_sprites()
    assert "hero-bot" in html
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/python -m pytest tests/test_theme.py -v -k hero`
Expected: `FAIL` — `ImportError: cannot import name 'HERO_CSS'` / `render_hero_stage`.

- [ ] **Step 3: Add `HERO_CSS`**

In `declutter/ui/theme.py`, append to the end of `APP_CSS`'s content (still inside the `<style>...</style>`, right before the closing `</style>` tag) — find the line `</style>` near the end of the `APP_CSS` string and insert this immediately before it:

```css
.hero-frame { position:relative; overflow:hidden; border-radius:6px; border:2px solid #4b3fa8; min-height:620px; }
.hero-stars { position:absolute; inset:0; pointer-events:none; opacity:0.75; background-image:
  radial-gradient(1.5px 1.5px at 5% 10%, #fff, transparent), radial-gradient(1px 1px at 10% 25%, #fff, transparent),
  radial-gradient(1px 1px at 16% 5%, #fff, transparent), radial-gradient(1.5px 1.5px at 22% 40%, #fff, transparent),
  radial-gradient(1px 1px at 28% 18%, #fff, transparent), radial-gradient(1px 1px at 34% 60%, #fff, transparent),
  radial-gradient(1.5px 1.5px at 40% 8%, #fff, transparent), radial-gradient(1px 1px at 46% 32%, #fff, transparent),
  radial-gradient(1px 1px at 52% 50%, #fff, transparent), radial-gradient(1.5px 1.5px at 58% 15%, #fff, transparent),
  radial-gradient(1px 1px at 64% 70%, #fff, transparent), radial-gradient(1px 1px at 70% 28%, #fff, transparent),
  radial-gradient(1.5px 1.5px at 76% 45%, #fff, transparent), radial-gradient(1px 1px at 82% 12%, #fff, transparent),
  radial-gradient(1px 1px at 88% 55%, #fff, transparent), radial-gradient(1.5px 1.5px at 94% 30%, #fff, transparent),
  radial-gradient(1px 1px at 8% 75%, #fff, transparent), radial-gradient(1px 1px at 18% 88%, #fff, transparent),
  radial-gradient(1.5px 1.5px at 30% 92%, #fff, transparent), radial-gradient(1px 1px at 44% 80%, #fff, transparent),
  radial-gradient(1px 1px at 56% 90%, #fff, transparent), radial-gradient(1.5px 1.5px at 68% 82%, #fff, transparent),
  radial-gradient(1px 1px at 78% 95%, #fff, transparent), radial-gradient(1px 1px at 92% 85%, #fff, transparent); }
.hero-twinkle { position:absolute; width:3px; height:3px; background:#ffd23f; border-radius:50%; box-shadow:0 0 6px #ffd23f; animation: hero-tw 2.4s ease-in-out infinite; }
@keyframes hero-tw { 0%,100% { opacity:0.3; } 50% { opacity:1; } }

.sprite { position:absolute; image-rendering: pixelated; filter: drop-shadow(0 0 6px rgba(0,0,0,0.6)); }
@keyframes driftA { 0% { translate:0 0; } 100% { translate:-18px 10px; } }
@keyframes driftB { 0% { translate:0 0; } 100% { translate:14px -12px; } }
@keyframes driftC { 0% { translate:0 0; } 100% { translate:-10px -14px; } }
@keyframes spin-slow { 0% { rotate:0deg; } 100% { rotate:360deg; } }

.hero-stage { display:flex; align-items:center; justify-content:space-between; padding:44px 56px; min-height:620px; box-sizing:border-box; position:relative; gap:24px; }
.hero-left { flex:1; display:flex; flex-direction:column; gap:34px; z-index:2; max-width:720px; }
.hero-right { z-index:2; flex-shrink:0; }
.hero-title { font-family:'Press Start 2P', monospace; color:#ffd23f; letter-spacing:2px; text-shadow: 0 0 28px rgba(255,210,63,0.6); font-size:72px; line-height:1.2; }
.hero-sub { font-family:'VT323', monospace; color:#7ee8fa; font-size:38px; line-height:1.25; }
.hero-btn { font-family:'Press Start 2P', monospace; background:transparent; border:3px solid #ffd23f; color:#ffd23f; padding:22px 28px; border-radius:4px; letter-spacing:1px; box-shadow: 0 0 16px rgba(255,210,63,0.3); font-size:19px; width:100%; box-sizing:border-box; }

.hero-bot { scale:2.75; }
```

Note: `driftA`/`driftB`/`driftC`/`spin-slow` use the individual `translate`/`rotate` properties (not the `transform` shorthand) for the same reason as Task 1's fix — so they compose cleanly with anything else animating `.sprite` in the future without one fighting the other.

- [ ] **Step 4: Add `render_hero_stage` and extend `render_mascot`**

In `declutter/ui/theme.py`, find the existing `_BENDER_HTML` constant and change its opening tag from:

```python
_BENDER_HTML = """
<div class="corner-bot">
```

to:

```python
_BENDER_HTML = """
<div class="{wrapper_class}">
```

Find the existing `render_mascot` function:

```python
def render_mascot(pose: str) -> str:
    brow_html = _BROW_HTML if pose == "frustrated" else ""
    caption = _CAPTIONS.get(pose, "")
    return _BENDER_HTML.format(pose=pose, brow_html=brow_html, caption=caption)
```

Replace it with:

```python
def render_mascot(pose: str, hero: bool = False) -> str:
    brow_html = _BROW_HTML if pose == "frustrated" else ""
    caption = _CAPTIONS.get(pose, "")
    wrapper_class = "hero-bot" if hero else "corner-bot"
    return _BENDER_HTML.format(pose=pose, brow_html=brow_html, caption=caption, wrapper_class=wrapper_class)
```

`declutter/ui/theme.py` currently has no imports at all (it's pure string constants and functions). Add this as the very first line of the file:

```python
from declutter.ui.sprites import render_hero_sprites
```

Then add this at the end of `declutter/ui/theme.py`:

```python
_HERO_TWINKLES = [
    (15, 20, 0), (55, 48, 0.9), (80, 35, 1.7), (30, 88, 0.5),
]


def render_hero_stage(pose: str) -> str:
    twinkles = "".join(
        f'<div class="hero-twinkle" style="top:{top}%; left:{left}%; animation-delay:{delay}s;"></div>'
        for top, left, delay in _HERO_TWINKLES
    )
    return (
        '<div class="hero-stars"></div>'
        + twinkles
        + render_hero_sprites()
        + render_mascot(pose, hero=True)
    )
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `.venv/bin/python -m pytest tests/test_theme.py -v`
Expected: all tests `PASS` (8 from Task 1 + 5 new = 13 total).

- [ ] **Step 6: Run the full suite to confirm no regressions**

Run: `.venv/bin/python -m pytest -v`
Expected: all 108 tests pass (103 from Task 3 + 5 new).

- [ ] **Step 7: Commit**

```bash
git add declutter/ui/theme.py tests/test_theme.py
git commit -m "feat(ui): add hero CSS and hero-scale mascot rendering for Screen 1"
```

---

## Task 5: Wire the hero layout into Screen 1, keep Screens 2–4 unchanged

**Files:**
- Modify: `declutter/ui/app.py`

**Interfaces:**
- Consumes: `declutter.ui.theme.render_hero_stage`, `declutter.ui.theme.HERO_CSS`.
- Produces: no new public interface — `main()` and `_screen_folder_picker()` keep their existing signatures.

This task has no new automated tests, matching Task 8's precedent — Streamlit's own rendering isn't meaningfully unit-testable, and everything it calls was already tested in Tasks 1–4. Task 6 is the manual verification step.

**Design note on keeping Screens 2–4 visually unchanged:** Screen 1's hero composition needs the full browser width, which requires switching `st.set_page_config(layout=...)` from Streamlit's default `"centered"` to `"wide"` — this is a single global setting, it can't be set per-screen. To stop Screens 2–4 from also going full-width, add a CSS rule that caps `div[data-testid="stMainBlockContainer"]`'s width back down to roughly its old centered size, *except* when the container has a `.hero-frame` descendant (Screen 1 only) — using the CSS `:has()` selector, which needs no JavaScript and no per-screen Python branching beyond emitting the `.hero-frame` element itself.

- [ ] **Step 1: Add the width-control CSS**

In `declutter/ui/theme.py`, add this to `APP_CSS` (insert before the closing `</style>` tag, alongside where `HERO_CSS` was added in Task 4 — or append directly after it):

```css
div[data-testid="stMainBlockContainer"] { max-width:780px; margin:0 auto; }
div[data-testid="stMainBlockContainer"]:has(.hero-frame) { max-width:100%; margin:0; padding-left:0; padding-right:0; }
```

- [ ] **Step 2: Rewrite `_screen_folder_picker`**

In `declutter/ui/app.py`, replace:

```python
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
```

with:

```python
def _screen_folder_picker():
    pose = mascot.mascot_pose_for(st.session_state.status)
    st.markdown(
        '<div class="hero-frame">'
        + theme.render_hero_stage(pose)
        + '<div class="hero-stage">'
        + '<div class="hero-left">'
        + '<div class="hero-title">THE FILE<br>SORTER</div>'
        + "<div class=\"hero-sub\">Point me at a messy folder.<br>I'll take it from here.</div>"
        + "</div><div class=\"hero-right\"></div></div></div>",
        unsafe_allow_html=True,
    )
    if st.button("CHOOSE A FOLDER"):
        chosen = pick_folder()
        if chosen:
            st.session_state.directory = chosen
            st.session_state.manifest = scanner.scan(chosen)
            st.session_state.session_paths = session.new_session_paths()
            st.session_state.screen = 2
            st.rerun()
```

Change the import line near the top of `declutter/ui/app.py` from:

```python
from declutter.ui.theme import APP_CSS, render_mascot
```

to:

```python
from declutter.ui import theme
from declutter.ui.theme import APP_CSS, render_mascot
```

(`render_mascot` stays imported directly since screens 2–4 still call it unqualified; `theme` is imported as a module too so `_screen_folder_picker` can call `theme.render_hero_stage`.)

**Why the button isn't inside the `.hero-frame` div:** Streamlit's native widgets (`st.button`, `st.popover`, etc.) always render as their own top-level blocks in the app's vertical stack — they can't be nested inside an HTML string emitted via `st.markdown`. The `<div class="hero-stage">` /`.hero-left` / `.hero-right` layout above renders the title and subtext (pure text, safe to put in the HTML string) and reserves the visual space via CSS `min-height`/padding, but the actual `st.button("CHOOSE A FOLDER")` call renders immediately after as Streamlit's own element — visually it lands directly below the hero frame rather than truly inside it, so give the button its own `.hero-btn`-styled treatment via `st.markdown` for a label above it or accept it sits just under the frame. Confirm during Task 6's manual smoke test whether this reads as visually disconnected; if so, the fix is CSS negative-margin pulling the button up into the frame's visual bottom edge, not a Python/Streamlit structural change.

- [ ] **Step 3: Add `layout="wide"` to page config**

In `declutter/ui/app.py`, change:

```python
def main():
    st.set_page_config(page_title="The File Sorter", page_icon="\U0001F47E")
```

to:

```python
def main():
    st.set_page_config(page_title="The File Sorter", page_icon="\U0001F47E", layout="wide")
```

- [ ] **Step 4: Verify the module still imports cleanly**

Run: `.venv/bin/python -c "import declutter.ui.app; print('OK')"`
Expected: prints `OK` with no import errors.

- [ ] **Step 5: Run the full suite to confirm no regressions**

Run: `.venv/bin/python -m pytest -v`
Expected: all 108 tests still pass (this task adds no new tests, changes no tested module's behavior).

- [ ] **Step 6: Commit**

```bash
git add declutter/ui/app.py declutter/ui/theme.py
git commit -m "feat(ui): wire the hero composition into Screen 1, keep Screens 2-4 at their current width"
```

---

## Task 6: Manual smoke test

**Files:** none (verification only)

Mirrors Task 9 of the original frontend plan — mocked tests can't catch real-browser CSS rendering, real macOS dialog behavior, or real-API response shapes, so this is a live, attended run before calling these fixes done.

- [ ] **Step 1: Run the full automated suite**

Run: `.venv/bin/python -m pytest -v`
Expected: all 108 tests pass, no failures.

- [ ] **Step 2: Generate a fresh synthetic messy folder**

Run:
```bash
.venv/bin/python -c "
from declutter.fixture_generator import generate_fixture
generate_fixture('/tmp/declutter_ui_smoke_test2', mess_level='medium', seed=2)
print('fixture ready at /tmp/declutter_ui_smoke_test2')
"
```
Expected: prints `fixture ready at /tmp/declutter_ui_smoke_test2`.

- [ ] **Step 3: Launch the app from a real Terminal (not a backgrounded/detached process)**

In a Terminal window opened directly (not through an agent-launched background shell — Task 2's fix should now make this safe even from a background shell, but verify the primary flow from a normal terminal first):

```bash
cd /Users/griffinmaklansky/dev/desktop-declutter-agent
.venv/bin/streamlit run streamlit_app.py
```

Expected: opens a browser tab, no crash, no traceback.

- [ ] **Step 4: Verify Screen 1's redesign**

- Confirm the page fills the full browser width (not the old narrow centered column).
- Confirm the starfield, twinkling stars, and 9 drifting sprites render with crisp pixel edges (not blurry/smoothed).
- Confirm Sort-Bot renders at the large hero scale in the idle pose, floating gently (this also verifies Task 1's animation-selector fix — if the float animation doesn't play, that fix didn't take).
- Confirm the title and subtext are large and readable, filling the middle of the frame rather than sitting cramped in a corner.
- Confirm "CHOOSE A FOLDER" is visually reasonable relative to the hero frame (see Task 5 Step 2's note — if it looks disconnected, note it as a follow-up, not a blocker).

- [ ] **Step 5: Verify the folder picker no longer crashes**

- Click "CHOOSE A FOLDER".
- Confirm a real native macOS folder-picker dialog opens — no crash, no traceback in the terminal.
- Select `/tmp/declutter_ui_smoke_test2`.
- Confirm the app advances to Screen 2 and shows the scanned files.

- [ ] **Step 6: Verify Screens 2–4 are visually unchanged**

- Confirm Screen 2 (scan results) renders in a narrow centered column like before, not full-width.
- Click through Propose Plan (Screen 3) and Apply (Screen 4) — confirm both are also still narrow/centered, and that the corner mascot (small scale, not hero scale) still renders correctly with its pose animations now actually playing (idle float, working antenna-pulse/eye-dart, frustrated tilt+red eyes, excited bob).

- [ ] **Step 7: Fix anything that breaks**

If any step above fails, fix it directly in the relevant file, add a regression test if the bug is in a tested module (Tasks 1–4's modules), and re-run Step 1 and the specific manual step that failed before continuing.

- [ ] **Step 8: Clean up and commit**

```bash
rm -rf /tmp/declutter_ui_smoke_test2 /tmp/space_pixels_src /tmp/space_pixels_preview /tmp/uibundle_preview
git status
```
If Step 7 produced any fixes, commit them now with a message describing the real bug found. If nothing needed fixing, there's nothing to commit.

- [ ] **Step 9: Update the wiki**

Update `wiki/pages/tools/desktop-declutter-agent.md`'s "Video Track" section: mark the frontend as fully built, tested, and visually finished, ready for step 4 (the filming sandbox account) per the plan already recorded there.
