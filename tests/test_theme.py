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


def test_render_mascot_has_no_blank_lines_in_the_html_block():
    # Streamlit's markdown renderer treats a run of <div> tags as raw HTML
    # only until the first blank line; after that it falls back to normal
    # Markdown parsing, and indented lines become an accidental code block.
    # A whitespace-only line (e.g. from an empty {brow_html} substitution
    # left alone on its own line) triggers this and breaks the mascot render.
    for pose in [IDLE, WORKING, FRUSTRATED, EXCITED]:
        lines = render_mascot(pose).strip("\n").split("\n")
        assert all(line.strip() for line in lines)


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
