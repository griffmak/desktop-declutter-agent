import pytest
from declutter.api_utils import call_with_retry, extract_text, parse_json_response


class FakeAPIError(Exception):
    def __init__(self, status_code):
        self.status_code = status_code
        super().__init__(f"status {status_code}")


def test_succeeds_on_first_try():
    calls = []

    def fn():
        calls.append(1)
        return "ok"

    result = call_with_retry(fn)
    assert result == "ok"
    assert len(calls) == 1


def test_retries_on_429_then_succeeds(monkeypatch):
    sleeps = []
    monkeypatch.setattr("declutter.api_utils.time.sleep", lambda s: sleeps.append(s))

    calls = {"n": 0}

    def fn():
        calls["n"] += 1
        if calls["n"] < 3:
            raise FakeAPIError(429)
        return "ok"

    result = call_with_retry(fn)
    assert result == "ok"
    assert calls["n"] == 3
    assert sleeps == [1.5, 3.0]


def test_retries_on_529_then_succeeds(monkeypatch):
    monkeypatch.setattr("declutter.api_utils.time.sleep", lambda s: None)
    calls = {"n": 0}

    def fn():
        calls["n"] += 1
        if calls["n"] < 2:
            raise FakeAPIError(529)
        return "ok"

    result = call_with_retry(fn)
    assert result == "ok"


def test_exhausts_retries_and_raises(monkeypatch):
    monkeypatch.setattr("declutter.api_utils.time.sleep", lambda s: None)

    def fn():
        raise FakeAPIError(429)

    with pytest.raises(FakeAPIError):
        call_with_retry(fn)


def test_does_not_retry_non_retryable_errors(monkeypatch):
    monkeypatch.setattr("declutter.api_utils.time.sleep", lambda s: None)
    calls = {"n": 0}

    def fn():
        calls["n"] += 1
        raise FakeAPIError(400)

    with pytest.raises(FakeAPIError):
        call_with_retry(fn)
    assert calls["n"] == 1


class FakeBlock:
    def __init__(self, type_, text=None):
        self.type = type_
        if text is not None:
            self.text = text


class FakeResponse:
    def __init__(self, blocks):
        self.content = blocks


def test_extract_text_finds_text_block_at_index_zero():
    response = FakeResponse([FakeBlock("text", "hello")])
    assert extract_text(response) == "hello"


def test_extract_text_skips_leading_thinking_block():
    # extended thinking puts a ThinkingBlock (no .text attribute) before the
    # actual text block — response.content[0] is not reliably the answer.
    response = FakeResponse([FakeBlock("thinking"), FakeBlock("text", "hello")])
    assert extract_text(response) == "hello"


def test_extract_text_raises_clear_error_when_no_text_block():
    response = FakeResponse([FakeBlock("thinking")])
    with pytest.raises(ValueError, match="no text block"):
        extract_text(response)


def test_parse_json_response_plain():
    assert parse_json_response('[{"a": 1}]') == [{"a": 1}]


def test_parse_json_response_strips_markdown_fence():
    # the model non-deterministically wraps JSON in a ```json fence
    fenced = '```json\n[{"src_path": "x", "dest_folder": "Images"}]\n```'
    assert parse_json_response(fenced) == [{"src_path": "x", "dest_folder": "Images"}]


def test_parse_json_response_strips_prose_preamble_and_trailer():
    wrapped = 'Here is the plan:\n{"score": 0.9}\nHope that helps!'
    assert parse_json_response(wrapped) == {"score": 0.9}


def test_parse_json_response_reraises_when_no_json_present():
    import json
    with pytest.raises(json.JSONDecodeError):
        parse_json_response("no json here at all")
