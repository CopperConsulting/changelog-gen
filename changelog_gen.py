#!/usr/bin/env python3
"""changelog-gen -- generate a CHANGELOG.md from conventional commits.

Built by Copper Consulting Agency (Baton Rouge, LA) as a portfolio product.
Stdlib only. No network access, no third-party dependencies.

Reads a git repository's log (``git log``) or a bundled sample git-log
fixture file and renders a CHANGELOG.md grouped by conventional-commit
type (feat, fix, docs, ...) with a version header.

Usage:
    python3 changelog_gen.py [--repo PATH] [--output FILE]
                             [--fixture FILE] [--version VERSION]
                             [--date YYYY-MM-DD] [--title TITLE]

Examples:
    python3 changelog_gen.py --repo . --output CHANGELOG.md
    python3 changelog_gen.py --fixture fixtures/sample-git-log.txt \\
        --output CHANGELOG.md --version 1.2.0
    python3 changelog_gen.py --repo /path/to/repo --version 0.3.0

The git log is read with a NUL/RS-delimited pretty format so commit
subjects and bodies containing newlines, pipes or quotes are parsed
exactly. The fixture file uses that same format, so the parser is
shared between the live-git path and the fixture path.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from collections import OrderedDict
from dataclasses import dataclass, field
from datetime import date as _date
from pathlib import Path

__version__ = "1.0.0"

# Conventional-commit types, in display order, with their headings.
TYPE_HEADINGS: OrderedDict[str, str] = OrderedDict(
    [
        ("feat", "Features"),
        ("fix", "Bug Fixes"),
        ("perf", "Performance Improvements"),
        ("refactor", "Code Refactoring"),
        ("docs", "Documentation"),
        ("style", "Styles"),
        ("test", "Tests"),
        ("build", "Build System"),
        ("ci", "Continuous Integration"),
        ("chore", "Chores"),
        ("revert", "Reverts"),
    ]
)
OTHER_HEADING = "Other Changes"

# e.g. "feat", "feat(api)", "feat(api)!: add thing", "fix: correct typo"
_SUBJECT_RE = re.compile(
    r"^(?P<type>[a-z]+)(?:\((?P<scope>[^)]+)\))?(?P<bang>!)?:\s*(?P<desc>.+)$",
    re.IGNORECASE,
)

# git log pretty format: fields separated by NUL, records by RS (\x1e).
# %H hash, %an author name, %ad author date (short), %s subject, %b body.
GIT_LOG_FORMAT = "%H%x00%an%x00%ad%x00%s%x00%b%x1e"
GIT_LOG_ARGS = ["log", "--date=short", f"--pretty=format:{GIT_LOG_FORMAT}"]


@dataclass
class Commit:
    """One parsed commit."""

    hash: str
    author: str
    date: str
    subject: str
    body: str = ""
    type: str = "other"
    scope: str = ""
    description: str = ""
    breaking: bool = False

    def __post_init__(self) -> None:
        parsed = parse_subject(self.subject)
        self.type = parsed["type"]
        self.scope = parsed["scope"]
        self.description = parsed["description"]
        self.breaking = parsed["breaking"] or is_breaking_body(self.body)


def parse_subject(subject: str) -> dict:
    """Parse a conventional-commit subject line.

    Returns a dict with keys: type, scope, description, breaking.
    Non-conventional subjects get type "other" and the whole subject
    as the description. Only the first line is parsed: a git subject
    (%s) is single-line, but a stray newline must not break parsing.
    """
    subject = subject.strip().splitlines()[0] if subject.strip() else ""
    match = _SUBJECT_RE.match(subject)
    if not match:
        return {
            "type": "other",
            "scope": "",
            "description": subject.strip(),
            "breaking": False,
        }
    ctype = match.group("type").lower()
    if ctype not in TYPE_HEADINGS:
        # Unknown-but-shaped type (e.g. "wip: ...") is still not a
        # recognised conventional type; keep it under Other Changes.
        return {
            "type": "other",
            "scope": "",
            "description": subject.strip(),
            "breaking": False,
        }
    return {
        "type": ctype,
        "scope": match.group("scope") or "",
        "description": match.group("desc").strip(),
        "breaking": bool(match.group("bang")),
    }


def is_breaking_body(body: str) -> bool:
    """True when the body contains a BREAKING CHANGE footer."""
    return bool(re.search(r"^BREAKING[ -]CHANGE:", body or "", re.MULTILINE))


def parse_log_text(text: str) -> list[Commit]:
    """Parse git-log output in the NUL/RS-delimited format into Commits.

    Blank records are skipped. A record with fewer than 5 fields is
    skipped rather than crashing the whole run.
    """
    commits: list[Commit] = []
    for record in text.split("\x1e"):
        record = record.strip("\n")
        if not record.strip():
            continue
        fields = record.split("\x00")
        if len(fields) < 5:
            continue
        commit_hash, author, commit_date, subject, body = fields[:5]
        commits.append(
            Commit(
                hash=commit_hash.strip(),
                author=author.strip(),
                date=commit_date.strip(),
                subject=subject.strip(),
                body=body.strip("\n"),
            )
        )
    return commits


def get_git_log(repo: Path) -> list[Commit]:
    """Run ``git log`` in *repo* and parse the result.

    Raises RuntimeError with git's stderr when git fails (e.g. not a
    repository, or a repository with no commits yet).
    """
    try:
        result = subprocess.run(
            ["git", "-C", str(repo)] + GIT_LOG_ARGS,
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError as exc:
        raise RuntimeError("git executable not found on PATH") from exc
    if result.returncode != 0:
        detail = result.stderr.strip() or "unknown git error"
        raise RuntimeError(f"git log failed in {repo}: {detail}")
    return parse_log_text(result.stdout)


def group_commits(commits: list[Commit]) -> OrderedDict[str, list[Commit]]:
    """Group commits by type, in TYPE_HEADINGS order, then Other last.

    Empty groups are omitted. Commit order within a group is preserved
    (newest first, as git log returns them).
    """
    groups: OrderedDict[str, list[Commit]] = OrderedDict()
    for ctype in TYPE_HEADINGS:
        members = [c for c in commits if c.type == ctype]
        if members:
            groups[ctype] = members
    others = [c for c in commits if c.type == "other"]
    if others:
        groups["other"] = others
    return groups


def render_changelog(
    commits: list[Commit],
    version: str,
    release_date: str | None = None,
    title: str = "Changelog",
) -> str:
    """Render the grouped commits as Markdown."""
    release_date = release_date or _date.today().isoformat()
    lines: list[str] = [f"# {title}", ""]
    lines.append(f"## [{version}] - {release_date}")
    lines.append("")

    if not commits:
        lines.append("_No commits found._")
        lines.append("")
        return "\n".join(lines)

    groups = group_commits(commits)
    for ctype, members in groups.items():
        heading = TYPE_HEADINGS.get(ctype, OTHER_HEADING)
        lines.append(f"### {heading}")
        lines.append("")
        for commit in members:
            entry = format_entry(commit)
            lines.append(entry)
            if commit.breaking:
                lines.append("  - **BREAKING CHANGE**")
        lines.append("")
    return "\n".join(lines)


def format_entry(commit: Commit) -> str:
    """Format one commit as a Markdown list item."""
    desc = commit.description
    if commit.scope:
        desc = f"**{commit.scope}:** {desc}"
    short_hash = commit.hash[:7] if commit.hash else ""
    suffix = f" ({short_hash})" if short_hash else ""
    return f"- {desc}{suffix}"


def build_changelog(
    repo: Path | None = None,
    fixture: Path | None = None,
    version: str = "Unreleased",
    release_date: str | None = None,
    title: str = "Changelog",
) -> str:
    """Load commits (fixture wins over repo) and render the changelog."""
    if fixture is not None:
        text = fixture.read_text(encoding="utf-8")
        commits = parse_log_text(text)
    elif repo is not None:
        commits = get_git_log(repo)
    else:
        raise ValueError("either repo or fixture is required")
    return render_changelog(commits, version, release_date, title)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="changelog-gen",
        description="Generate a CHANGELOG.md from conventional commits.",
    )
    parser.add_argument(
        "--repo",
        type=Path,
        default=Path("."),
        help="git repository to read (default: current directory)",
    )
    parser.add_argument(
        "--fixture",
        type=Path,
        default=None,
        help="sample git-log fixture file to read instead of a repo",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="write the changelog here (default: print to stdout)",
    )
    parser.add_argument(
        "--version",
        default="Unreleased",
        help="version label for the header (default: Unreleased)",
    )
    parser.add_argument(
        "--date",
        default=None,
        help="release date YYYY-MM-DD (default: today)",
    )
    parser.add_argument(
        "--title",
        default="Changelog",
        help="top-level heading (default: Changelog)",
    )
    args = parser.parse_args(argv)

    try:
        if args.fixture is not None:
            if not args.fixture.is_file():
                print(f"error: fixture not found: {args.fixture}", file=sys.stderr)
                return 2
            markdown = build_changelog(
                fixture=args.fixture,
                version=args.version,
                release_date=args.date,
                title=args.title,
            )
        else:
            if not args.repo.is_dir():
                print(f"error: repo not found: {args.repo}", file=sys.stderr)
                return 2
            markdown = build_changelog(
                repo=args.repo,
                version=args.version,
                release_date=args.date,
                title=args.title,
            )
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.output is not None:
        args.output.write_text(markdown, encoding="utf-8")
        print(f"Wrote {args.output}")
    else:
        print(markdown, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
