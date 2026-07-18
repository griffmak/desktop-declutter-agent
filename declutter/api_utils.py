import time

RETRY_DELAYS = [1.5, 3.0]
RETRYABLE_STATUS_CODES = (429, 529)


def call_with_retry(fn, *args, **kwargs):
    last_exc = None
    for attempt in range(len(RETRY_DELAYS) + 1):
        try:
            return fn(*args, **kwargs)
        except Exception as exc:
            status_code = getattr(exc, "status_code", None)
            if status_code not in RETRYABLE_STATUS_CODES:
                raise
            last_exc = exc
            if attempt < len(RETRY_DELAYS):
                time.sleep(RETRY_DELAYS[attempt])
    raise last_exc
