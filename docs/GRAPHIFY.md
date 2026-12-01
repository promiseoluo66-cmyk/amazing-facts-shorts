# Graphify codebase map

This repository uses the official Graphify CLI to build a code-only knowledge graph.

## Automated workflow

The `Graphify Codebase Map` workflow runs:
- Manually through GitHub Actions (`workflow_dispatch`).
- Weekly on Monday at 03:17 UTC.
- When relevant project source, tests, docs, or workflow files change on `main`.
- On matching pull requests targeting `main`.

It installs the official PyPI package `graphifyy` (the CLI command is `graphify`) and runs:

```bash
GRAPHIFY_BACKEND=none graphify extract . --code-only --out .
```

This keeps the graph build free of AI API keys and external model calls. Graphify's code parser uses local AST analysis. The workflow validates `graphify-out/graph.json` and uploads the generated `graphify-out/` directory as a GitHub Actions artifact for 14 days.

## Where to find the graph

1. Open this repository on GitHub.
2. Open **Actions**.
3. Select **Graphify Codebase Map**.
4. Open a successful run.
5. Download the artifact named `amazing-facts-graphify-<run number>`.

The graph is generated as a workflow artifact, not committed to the source tree, so generated data does not bloat the repository or trigger an endless commit/workflow loop.

## Local use

With Python 3.11.5–3.14 installed:

```bash
python -m pip install graphifyy==0.9.124
GRAPHIFY_BACKEND=none graphify extract . --code-only --out .
graphify query "How do the production stages connect?"
graphify path "generate_script.py" "render.py"
graphify explain "telegram_control.py"
```

## Scope and limitations

- Code-only mode avoids requiring an AI API key.
- Graphify can map code relationships and supported project configuration.
- This workflow does not analyse binary video assets or perform semantic extraction of documents.
- The graph is a map to support engineering decisions; it does not replace tests or prove runtime behaviour.
- Generated graph files are not committed to the repository.
