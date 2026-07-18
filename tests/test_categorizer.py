import json
from declutter.categorizer import propose_plan, DEFAULT_MODEL


class FakeThinkingBlock:
    def __init__(self):
        self.type = "thinking"
        self.thinking = "reasoning about folder structure..."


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


def test_parses_plan_from_response():
    manifest = [
        {"src_path": "/d/a.jpg", "name": "a.jpg", "ext": ".jpg"},
        {"src_path": "/d/b.pdf", "name": "b.pdf", "ext": ".pdf"},
    ]
    response_json = json.dumps([
        {"src_path": "/d/a.jpg", "dest_folder": "Photos"},
        {"src_path": "/d/b.pdf", "dest_folder": "Documents"},
    ])
    client = FakeClient(response_json)

    plan = propose_plan(manifest, client, model="test-model")

    assert plan == [
        {"src_path": "/d/a.jpg", "dest_folder": "Photos"},
        {"src_path": "/d/b.pdf", "dest_folder": "Documents"},
    ]


def test_sends_manifest_and_model_to_client():
    manifest = [{"src_path": "/d/a.jpg", "name": "a.jpg", "ext": ".jpg"}]
    client = FakeClient(json.dumps([{"src_path": "/d/a.jpg", "dest_folder": "Photos"}]))

    propose_plan(manifest, client, model="test-model")

    assert client.calls[0]["model"] == "test-model"
    assert "a.jpg" in client.calls[0]["messages"][0]["content"]


def test_includes_prior_feedback_when_given():
    manifest = [{"src_path": "/d/a.jpg", "name": "a.jpg", "ext": ".jpg"}]
    client = FakeClient(json.dumps([{"src_path": "/d/a.jpg", "dest_folder": "Photos"}]))

    propose_plan(manifest, client, model="test-model", prior_feedback="too many folders")

    assert "too many folders" in client.calls[0]["messages"][0]["content"]


def test_parses_plan_when_response_has_leading_thinking_block():
    # extended thinking can put a ThinkingBlock (no .text) before the answer;
    # content[0] is not reliably the JSON payload.
    manifest = [{"src_path": "/d/a.jpg", "name": "a.jpg", "ext": ".jpg"}]
    response_json = json.dumps([{"src_path": "/d/a.jpg", "dest_folder": "Photos"}])
    client = FakeClient(response_json, with_thinking_block=True)

    plan = propose_plan(manifest, client, model="test-model")

    assert plan == [{"src_path": "/d/a.jpg", "dest_folder": "Photos"}]


def test_raises_clear_error_on_malformed_json():
    manifest = [{"src_path": "/d/a.jpg", "name": "a.jpg", "ext": ".jpg"}]
    client = FakeClient("not json")

    try:
        propose_plan(manifest, client, model="test-model")
        assert False, "expected ValueError"
    except ValueError as exc:
        assert "malformed" in str(exc).lower()
