import json

from declutter.api_utils import call_with_retry, extract_text, parse_json_response

DEFAULT_MODEL = "claude-sonnet-5"

SYSTEM_PROMPT = (
    "You are critiquing a proposed file-organization plan for semantic quality only "
    "(do not worry about folder counts or nesting depth, those are checked separately). "
    "Look for misplaced files: does a file's category actually match its destination "
    "folder given its name and extension? "
    "Respond with ONLY a JSON object, no prose, no markdown fences: "
    '{"score": <float 0.0-1.0>, "feedback": "<one or two sentences of concrete feedback>"}.'
)


def _build_prompt(manifest, plan):
    names_by_path = {m["src_path"]: m["name"] for m in manifest}
    lines = []
    for item in plan:
        name = names_by_path.get(item["src_path"], item["src_path"])
        lines.append(json.dumps({"name": name, "dest_folder": item["dest_folder"]}))
    return "Proposed plan:\n" + "\n".join(lines)


def score_plan(manifest, plan, client, model=DEFAULT_MODEL):
    prompt = _build_prompt(manifest, plan)

    def _call():
        return client.messages.create(
            model=model,
            max_tokens=2048,  # small JSON output, but extended-thinking tokens count against this too, so leave headroom above the ~600 thinking overhead
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        )

    response = call_with_retry(_call)
    text = extract_text(response).strip()
    try:
        result = parse_json_response(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"malformed JSON response from critic: {exc}") from exc

    result["score"] = max(0.0, min(1.0, float(result["score"])))
    return result
