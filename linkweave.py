#!/usr/bin/env python3
"""linkweave: Cross-repository reference mapper for multi-repo ecosystems.

Given a list of GitHub repository URLs, linkweave fetches each repo's README,
extracts cross-references (links to other repos in the same GitHub org),
builds a reference matrix, and flags orphan repos with no inbound links.

Usage:
    python -m linkweave https://github.com/org/repo1 https://github.com/org/repo2
    python -m linkweave --local /path/to/repos --org myorg
    python -m linkweave --org gradence100 --format json

Zero external dependencies - uses only Python stdlib.
"""

import argparse
import json
import os
import re
import sys
import urllib.request
import urllib.error

GITHUB_REPO_PATTERN = re.compile(
    r"(?:https?://)?(?:www\.)?github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)"
)


def fetch_readme(repo_full):
    """Fetch the raw README.md for a GitHub repo. Tries main then master."""
    for branch in ("main", "master"):
        url = f"https://raw.githubusercontent.com/{repo_full}/{branch}/README.md"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "linkweave/1.0"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except (urllib.error.HTTPError, urllib.error.URLError):
            continue
    return None


def read_local_readme(repo_dir):
    """Read README.md from a local directory."""
    for name in ("README.md", "README", "readme.md"):
        path = os.path.join(repo_dir, name)
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                return f.read()
    return None


def extract_repo_links(readme_text):
    """Extract all GitHub repo references (owner/name) from README text."""
    if not readme_text:
        return set()
    return set(GITHUB_REPO_PATTERN.findall(readme_text))


def build_matrix(repos, local_dirs=None, org_filter=None):
    """Build a cross-reference matrix for the given list of repos."""
    repo_set = set(repos)
    all_refs = {}
    fetch_errors = []

    for repo in repos:
        short_name = repo.split("/")[-1]
        readme_text = None
        if local_dirs and short_name in local_dirs:
            readme_text = read_local_readme(local_dirs[short_name])
        elif local_dirs and repo in local_dirs:
            readme_text = read_local_readme(local_dirs[repo])
        if readme_text is None:
            readme_text = fetch_readme(repo)
        if readme_text is None:
            fetch_errors.append(repo)
            all_refs[repo] = set()
            continue
        links = extract_repo_links(readme_text)
        if org_filter:
            links = {r for r in links if r.startswith(org_filter + "/")}
        else:
            links = {r for r in links if r in repo_set}
        all_refs[repo] = links

    inbound = {r: [] for r in repos}
    for repo, outbound in all_refs.items():
        for target in outbound:
            if target in inbound:
                inbound[target].append(repo)

    matrix = {}
    for repo in repos:
        outbound = sorted(all_refs.get(repo, set()))
        inbound_list = sorted(inbound.get(repo, []))
        matrix[repo] = {
            "outbound_count": len(outbound),
            "inbound_count": len(inbound_list),
            "outbound": outbound,
            "inbound": inbound_list,
        }

    orphans = [r for r in repos if inbound.get(r, []) == []]
    islands = [r for r in repos if matrix[r]["outbound_count"] + matrix[r]["inbound_count"] <= 1]

    return {
        "matrix": matrix,
        "orphans": orphans,
        "islands": islands,
        "fetch_errors": fetch_errors,
        "total_repos": len(repos),
        "total_cross_refs": sum(len(v) for v in all_refs.values()),
    }


def format_text(result):
    """Format results as human-readable text."""
    lines = []
    lines.append("=== linkweave: Cross-Repository Reference Report ===")
    lines.append(f"Total repos: {result['total_repos']}")
    lines.append(f"Total cross-references: {result['total_cross_refs']}")
    lines.append("")
    if result.get("fetch_errors"):
        lines.append("FETCH ERRORS (README not accessible):")
        for r in result["fetch_errors"]:
            lines.append(f"  ! {r}")
        lines.append("")
    if result.get("orphans"):
        lines.append(f"ORPHAN REPOS (no inbound links): {len(result['orphans'])}")
        for r in result["orphans"]:
            lines.append(f"  - {r}")
        lines.append("")
    if result.get("islands"):
        lines.append(f"ISLAND REPOS (<=1 total cross-refs): {len(result['islands'])}")
        for r in result["islands"]:
            m = result["matrix"][r]
            lines.append(f"  - {r} (out={m['outbound_count']}, in={m['inbound_count']})")
        lines.append("")
    lines.append("REFERENCE MATRIX:")
    lines.append(f"{'Repo':<45} {'Out':>3} {'In':>3}")
    lines.append("-" * 55)
    for repo in sorted(result["matrix"].keys()):
        m = result["matrix"][repo]
        lines.append(f"{repo:<45} {m['outbound_count']:>3} {m['inbound_count']:>3}")
    lines.append("")
    return "\n".join(lines)


def format_markdown(result):
    """Format results as a Markdown table."""
    lines = []
    lines.append("# linkweave Cross-Reference Report")
    lines.append("")
    lines.append(f"- Total repos: {result['total_repos']}")
    lines.append(f"- Total cross-references: {result['total_cross_refs']}")
    if result.get("orphans"):
        lines.append(f"- Orphan repos: {len(result['orphans'])}")
    if result.get("islands"):
        lines.append(f"- Island repos: {len(result['islands'])}")
    lines.append("")
    lines.append("| Repo | Outbound | Inbound | Status |")
    lines.append("|------|----------|---------|--------|")
    for repo in sorted(result["matrix"].keys()):
        m = result["matrix"][repo]
        if repo in result.get("orphans", []):
            status = "orphan"
        elif repo in result.get("islands", []):
            status = "island"
        else:
            status = "connected"
        lines.append(f"| {repo} | {m['outbound_count']} | {m['inbound_count']} | {status} |")
    lines.append("")
    return "\n".join(lines)


def main(argv=None):
    import sys as _sys
    parser = argparse.ArgumentParser(
        description="Cross-repository reference mapper for multi-repo ecosystems."
    )
    parser.add_argument("repos", nargs="*", help="GitHub repo URLs or owner/name pairs")
    parser.add_argument("--org", help="GitHub org to scan")
    parser.add_argument("--local", nargs="*", metavar="DIR",
                        help="Local repo directories to scan instead of fetching")
    parser.add_argument("--format", choices=["text", "json", "markdown"],
                        default="text", help="Output format (default: text)")
    parser.add_argument("--list", metavar="FILE",
                        help="Read repo list from file (one per line)")
    args = parser.parse_args(argv)

    repos = list(args.repos)
    if args.list:
        with open(args.list, "r") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    repos.append(line)
    if not repos:
        parser.print_help()
        return 1

    normalized = []
    for r in repos:
        m = re.match(r"https?://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)", r)
        if m:
            normalized.append(m.group(1))
        else:
            normalized.append(r)

    local_dirs = None
    if args.local:
        local_dirs = {}
        for d in args.local:
            name = os.path.basename(os.path.normpath(d))
            local_dirs[name] = d

    result = build_matrix(normalized, local_dirs, org_filter=args.org)

    if args.format == "json":
        print(json.dumps(result, indent=2, ensure_ascii=False))
    elif args.format == "markdown":
        print(format_markdown(result))
    else:
        print(format_text(result))
    return 0 if not result.get("fetch_errors") else 2


if __name__ == "__main__":
    sys.exit(main())
