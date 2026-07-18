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
