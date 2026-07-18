import json
from declutter.critic import score_plan, DEFAULT_MODEL


class FakeContentBlock:
    def __init__(self, text):
        self.text = text


class FakeResponse:
    def __init__(self, text):
        self.content = [FakeContentBlock(text)]


class FakeClient:
    def __init__(self, response_text):
        self.response_text = response_text
        self.calls = []

        class _Messages:
            def create(inner_self, **kwargs):
                self.calls.append(kwargs)
                return FakeResponse(self.response_text)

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
