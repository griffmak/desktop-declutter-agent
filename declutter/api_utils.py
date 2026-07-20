import json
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


def extract_text(response) -> str:
    # extended thinking puts a ThinkingBlock before the actual text block, so
    # content[0] is not reliably the answer — find the text block by type.
    for block in response.content:
        if getattr(block, "type", None) == "text":
            return block.text
    raise ValueError("no text block found in API response")


def parse_json_response(text):
    # The model is asked for raw JSON but non-deterministically wraps it in
    # ```fences``` or adds a prose preamble/trailer, so json.loads(whole_text)
    # fails at char 0. Try the whole string first; if that fails, slice to the
    # outermost bracket pair (handles both the categorizer's [...] array and the
    # critic's {...} object) and retry.
    t = text.strip()
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        starts = [i for i in (t.find("["), t.find("{")) if i != -1]
        ends = [i for i in (t.rfind("]"), t.rfind("}")) if i != -1]
        if starts and ends and min(starts) < max(ends):
            return json.loads(t[min(starts):max(ends) + 1])
        raise
