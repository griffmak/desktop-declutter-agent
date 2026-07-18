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
