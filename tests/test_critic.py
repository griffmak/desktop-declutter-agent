import json
from declutter.critic import score_plan, DEFAULT_MODEL


class FakeThinkingBlock:
    def __init__(self):
        self.type = "thinking"
        self.thinking = "reasoning about the plan..."


class FakeContentBlock:
    def __init__(self, text):
        self.type = "text"
        self.text = text


class FakeResponse:
    def __init__(self, text, with_thinking_block=False):
        blocks = [FakeThinkingBlock()] if with_thinking_block else []
        blocks.append(FakeContentBlock(text))
        self.content = blocks


class FakeClient:
    def __init__(self, response_text, with_thinking_block=False):
        self.response_text = response_text
        self.with_thinking_block = with_thinking_block
        self.calls = []

        class _Messages:
            def create(inner_self, **kwargs):
                self.calls.append(kwargs)
                return FakeResponse(self.response_text, self.with_thinking_block)

        self.messages = _Messages()


def test_parses_score_and_feedback():
    manifest = [{"src_path": "/d/a.jpg", "name": "a.jpg", "ext": ".jpg"}]
    plan = [{"src_path": "/d/a.jpg", "dest_folder": "Photos"}]
    response_json = json.dumps({"score": 0.85, "feedback": "looks good"})
    client = FakeClient(response_json)

    result = score_plan(manifest, plan, client, model="test-model")

    assert result == {"score": 0.85, "feedback": "looks good"}


def test_does_not_send_rationale_only_raw_plan():
    manifest = [{"src_path": "/d/a.jpg", "name": "a.jpg", "ext": ".jpg"}]
    plan = [{"src_path": "/d/a.jpg", "dest_folder": "Photos"}]
    client = FakeClient(json.dumps({"score": 0.5, "feedback": "ok"}))

    score_plan(manifest, plan, client, model="test-model")

    sent_content = client.calls[0]["messages"][0]["content"]
    assert "dest_folder" in sent_content
    assert "rationale" not in sent_content.lower()


def test_parses_score_when_response_has_leading_thinking_block():
    manifest = [{"src_path": "/d/a.jpg", "name": "a.jpg", "ext": ".jpg"}]
    plan = [{"src_path": "/d/a.jpg", "dest_folder": "Photos"}]
    response_json = json.dumps({"score": 0.85, "feedback": "looks good"})
    client = FakeClient(response_json, with_thinking_block=True)

    result = score_plan(manifest, plan, client, model="test-model")

    assert result == {"score": 0.85, "feedback": "looks good"}


def test_raises_clear_error_on_malformed_json():
    manifest = [{"src_path": "/d/a.jpg", "name": "a.jpg", "ext": ".jpg"}]
    plan = [{"src_path": "/d/a.jpg", "dest_folder": "Photos"}]
    client = FakeClient("not json")

    try:
        score_plan(manifest, plan, client, model="test-model")
        assert False, "expected ValueError"
    except ValueError as exc:
        assert "malformed" in str(exc).lower()


def test_clamps_score_into_valid_range():
    manifest = [{"src_path": "/d/a.jpg", "name": "a.jpg", "ext": ".jpg"}]
    plan = [{"src_path": "/d/a.jpg", "dest_folder": "Photos"}]
    client = FakeClient(json.dumps({"score": 1.5, "feedback": "great"}))

    result = score_plan(manifest, plan, client, model="test-model")

    assert result["score"] == 1.0
