# Desktop Declutter Agent

CLI tool that scans a messy directory and reorganizes it via an AI categorize/critique loop.

## Setup

    python -m venv .venv
    source .venv/bin/activate
    pip install -e ".[dev]"
    export ANTHROPIC_API_KEY=sk-...

Model used for categorization/critique defaults to `claude-sonnet-5`; override with
`DECLUTTER_MODEL` if Anthropic's current model naming has moved on since this was written —
check https://docs.anthropic.com/en/docs/about-claude/models before a real (non-mocked) run.

## Usage

    declutter scan ~/Desktop
    declutter plan ~/Desktop --out plan.json
    declutter apply plan.json ~/Desktop --yes
    declutter undo undo.jsonl

`apply` without `--yes` prints the plan and exits without touching any files.

## Tests

    pytest
