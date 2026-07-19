# Streamlit frontend remaining bugs: Brainstorm / Discovery Notes
Date: 2026-07-19 · Goal: resolve two remaining bugs found during Task 9's manual smoke test — (1) Sort-Bot mascot layout is inline next to the title instead of corner-pinned, (2) "CHOOSE A FOLDER" doesn't open a working native dialog when the Streamlit server is launched detached from the agent's background shell.

## Summary / key decisions
- Folder-picker crash is real, root-caused, and its fix is validated: tkinter's `Tk()` must run on the main thread on macOS, but Streamlit runs button-callback code on a worker thread. Fix = spawn the dialog in a subprocess (own main thread). Confirmed working via an isolated reproduction script. Still needs to be wired into `declutter/ui/folder_picker.py`.
- Mascot corner-pinning (Bug #1) got superseded by a bigger ask: redesign the whole front page to feel like a "video game loading screen" -- big, engaging, cleaner overall. Moved to a separate visual brainstorming session.

## Q&A log

### Q1 — Is the folder-picker bug real, or a test-harness artifact from my detached background launch?
- Asked: run `streamlit run streamlit_app.py` yourself in your own Terminal (no nohup/disown) and click CHOOSE A FOLDER — does a real dialog open?
- Captured: **Real bug, confirmed.** Running it plainly in the user's own Terminal still crashes — but harder than expected: it's a fatal native Objective-C exception, not a catchable Python exception:
  ```
  *** Terminating app due to uncaught exception 'NSInternalInconsistencyException',
  reason: 'NSWindow should only be instantiated on the main thread!'
  ```
  Stack trace shows it originates in `_tkinter_create` → `Tkapp_New` → `TkpInit` → `TkMacOSXMakeRealWindowExist` → Cocoa's `NSWindow` init. The whole Python process aborts (`zsh: abort`), taking the entire Streamlit server down with it — not just the one script rerun.
  - **Root cause:** Streamlit executes the app script (including button-click callbacks like `pick_folder()`) on a worker thread, not the main thread. macOS Cocoa/AppKit requires `NSWindow` creation (which `tkinter.Tk()` triggers under the hood via Tk's Aqua backend) to happen on the main thread — full stop, unconditionally, enforced at the Objective-C runtime level. This is a documented macOS-specific tkinter+threading incompatibility, not something a `try/except` in Python can catch or recover from (it's not a Python-level exception).
  - This invalidates the design spec's assumption (`docs/superpowers/specs/2026-07-18-desktop-declutter-frontend-design.md` line 14): "A button opens a native OS folder-choose dialog via `tkinter.filedialog.askdirectory()` (works fine invoked from a local Streamlit process — no extra dependency)." That assumption does not hold on macOS with this Streamlit version's threading model.
- Flags: none — root cause is confirmed, not speculative.

### Q2 — How should we fix the folder picker, and how do we validate the fix before committing to it?
- Asked: subprocess-tkinter (matches spec, cross-platform) vs osascript (macOS-only, simpler) -- and user pushed back asking how to validate the recommendation before acting on it.
- Captured: user wants the recommendation proven, not just asserted. Wrote an isolated throwaway validation script (`brainstorms/validate_subprocess_tkinter.py`) that reproduces Streamlit's exact threading model (a background thread, same as where Streamlit runs button callbacks) and spawns tkinter's `askdirectory()` in a subprocess from that thread -- without needing Streamlit itself. User is to run it themselves (`python3 brainstorms/validate_subprocess_tkinter.py`) in their own Terminal. Success = real dialog opens, no crash, clean exit either way (choose or cancel).
- Flags: none -- validated.
- **Result: CONFIRMED FIX WORKS.** User ran the script in their own Terminal. A real native folder dialog opened; user selected a folder; script printed:
  ```
  subprocess returncode: 0
  subprocess stdout: '/System/Applications\n'
  subprocess stderr: (none)
  ```
  Clean exit, no crash, no abort. Subprocess-based tkinter, called from a background thread (mimicking Streamlit's real execution model), fully avoids the NSWindow main-thread violation.
- **Decision: go with subprocess-tkinter** (not osascript) for the real fix in `declutter/ui/folder_picker.py`. Matches the already-approved design spec's tech stack (tkinter, stdlib only), proven to work, cross-platform.

### Q3 — Should Sort-Bot be truly pinned to a screen corner, or just visually separated from the title?
- Asked: fixed-position corner-pinning vs. modest right-alignment within the content column.
- Captured: user superseded this question -- instead of a narrow layout tweak, they want to brainstorm the whole front page's look and feel: "make the front page look cleaner all together... look like a true video game loading screen. big and engaging." Wants to test visual options locally before committing.
- Flags: this pivots Bug #1 from a scoped bug-fix into a broader visual design brainstorm, handled in a separate session via superpowers:brainstorming (with the visual companion, since it's explicitly a visual/mockup question). Not resolved here.

## Open flags (pending input)
- Front-page visual redesign ("video game loading screen" direction) -> being brainstormed separately via superpowers:brainstorming + visual companion.
- Folder-picker fix (subprocess-tkinter, validated) -> still needs to be implemented in `declutter/ui/folder_picker.py` and tested -- not yet applied to the real codebase.
