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
