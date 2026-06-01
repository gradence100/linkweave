# linkweave

Cross-repository reference mapper for multi-repo ecosystems.

If your organization maintains dozens of GitHub repositories and you no
longer know which ones link to each other — or which ones have become
orphans with no inbound references — linkweave gives you an answer in
one command.

## Quick start

.. code-block:: bash

    python -m linkweave https://github.com/org/repo1 https://github.com/org/repo2
    python -m linkweave --org gradence100 --format markdown
    python -m linkweave --list repos.txt --format json

## Installation

Zero external dependencies — linkweave uses only the Python standard library.

.. code-block:: bash

    git clone <repo-url>
    cd linkweave
    python -m linkweave --help

Or install with pip:

.. code-block:: bash

    pip install .
    linkweave --help

## What it does

For each repository, linkweave reports:

- **Outbound** — which other repos the README links to
- **Inbound** — which other repos link back to this one
- **Orphans** — repos with zero inbound links
- **Islands** — repos with very few total cross-refs

Use cases:

- **Ecosystem health** — find orphan projects that drifted away
- **Migration planning** — before deprecating a repo, know who links to it
- **Onboarding** — see which repos are central vs peripheral
- **Documentation audits** — ensure READMEs cross-reference related projects

## Usage

.. code-block:: bash

    python -m linkweave --org gradence100 --format markdown
    python -m linkweave --local ./md-graph ./depchain --format json
    python -m linkweave --list repos.txt

## Output formats

- text: human-readable terminal report (default)
- json: machine parsing / CI
- markdown: embed in docs

## Exit codes

- 0: all READMEs fetched ok
- 1: argument error
- 2: some READMEs could not be fetched

## Requirements

- Python 3.7+
- No third-party packages

## License

MIT
