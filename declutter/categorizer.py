import json

from declutter.api_utils import call_with_retry, extract_text, parse_json_response

DEFAULT_MODEL = "claude-sonnet-5"

SYSTEM_PROMPT = (
    "You are organizing a messy directory into a clean folder taxonomy. "
    "Respond with ONLY a JSON array, no prose, no markdown fences. "
    "Each element must be an object with exactly two keys: "
    '"src_path" (copied verbatim from the input) and "dest_folder" '
    "(a short, sensible folder name or nested path like \"Documents/Tax\" "
    "using at most one level of nesting). "
    "Group similar files together. Aim for a small number of clear categories, "
    "not one folder per file and not one giant catch-all folder."
)


def _build_prompt(manifest, prior_feedback=None):
    lines = [json.dumps({"src_path": m["src_path"], "name": m["name"], "ext": m["ext"]})
             for m in manifest]
    prompt = "Files to organize:\n" + "\n".join(lines)
    if prior_feedback:
        prompt += (
            "\n\nFeedback on your previous proposal, address it in this one: "
            + prior_feedback
        )
    return prompt


def propose_plan(manifest, client, model=DEFAULT_MODEL, prior_feedback=None):
    prompt = _build_prompt(manifest, prior_feedback)

    def _call():
        return client.messages.create(
            model=model,
            max_tokens=16384,  # one plan entry per file + extended-thinking tokens both count here; 4096 truncated the JSON on real ~70-file desktops (stop_reason=max_tokens)
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        )

    response = call_with_retry(_call)
    text = extract_text(response).strip()
    try:
        plan = parse_json_response(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"malformed JSON response from categorizer: {exc}") from exc
    return plan
