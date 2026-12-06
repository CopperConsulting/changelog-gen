"""Tests for changelog-gen. Stdlib unittest only.

Run from the changelog-gen directory:
    python3 -m unittest discover -v
"""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import changelog_gen
from changelog_gen import (
    Commit,
    build_changelog,
    format_entry,
    get_git_log,
    group_commits,
    is_breaking_body,
    parse_log_text,
    parse_subject,
    render_changelog,
)

BASE = Path(__file__).resolve().parent.parent
FIXTURE = BASE / "fixtures" / "sample-git-log.txt"


def make_commit(subject, body="", commit_hash="abc1234def5678"):
    return Commit(
        hash=commit_hash,
        author="Copper Consulting Agency",
        date="2026-12-06",
        subject=subject,
        body=body,
    )


class TestParseSubject(unittest.TestCase):
    def test_feat_with_scope(self):
        parsed = parse_subject("feat(api): add JSON export")
        self.assertEqual(parsed["type"], "feat")
        self.assertEqual(parsed["scope"], "api")
        self.assertEqual(parsed["description"], "add JSON export")
        self.assertFalse(parsed["breaking"])

    def test_fix_without_scope(self):
        parsed = parse_subject("fix: correct a typo")
        self.assertEqual(parsed["type"], "fix")
        self.assertEqual(parsed["scope"], "")
        self.assertEqual(parsed["description"], "correct a typo")

    def test_breaking_bang(self):
        parsed = parse_subject("feat!: change the default output file")
        self.assertTrue(parsed["breaking"])
        self.assertEqual(parsed["type"], "feat")

    def test_breaking_bang_with_scope(self):
        parsed = parse_subject("fix(parser)!: drop the old format")
        self.assertTrue(parsed["breaking"])
        self.assertEqual(parsed["scope"], "parser")

    def test_non_conventional_goes_to_other(self):
        parsed = parse_subject("update dependencies")
        self.assertEqual(parsed["type"], "other")
        self.assertEqual(parsed["description"], "update dependencies")

    def test_unknown_type_goes_to_other(self):
        parsed = parse_subject("wip: half-done thing")
        self.assertEqual(parsed["type"], "other")

    def test_all_recognised_types(self):
        for ctype in changelog_gen.TYPE_HEADINGS:
            parsed = parse_subject(f"{ctype}: something happened")
            self.assertEqual(parsed["type"], ctype, ctype)

    def test_case_insensitive_type(self):
        parsed = parse_subject("Feat: capitalised type")
        self.assertEqual(parsed["type"], "feat")


class TestBreakingBody(unittest.TestCase):
    def test_breaking_change_footer(self):
        self.assertTrue(is_breaking_body("Some notes\n\nBREAKING CHANGE: old flag removed"))

    def test_breaking_hyphen_variant(self):
        self.assertTrue(is_breaking_body("BREAKING-CHANGE: old flag removed"))

    def test_no_breaking(self):
        self.assertFalse(is_breaking_body("Just a normal body."))
        self.assertFalse(is_breaking_body(""))

    def test_commit_breaking_from_body(self):
        commit = make_commit("fix: adjust output", body="BREAKING CHANGE: format changed")
        self.assertTrue(commit.breaking)


class TestParseLogText(unittest.TestCase):
    def test_fixture_parses_to_ten_commits(self):
        commits = parse_log_text(FIXTURE.read_text(encoding="utf-8"))
        self.assertEqual(len(commits), 10)

    def test_fixture_first_commit_fields(self):
        commits = parse_log_text(FIXTURE.read_text(encoding="utf-8"))
        first = commits[0]
        self.assertEqual(first.type, "feat")
        self.assertEqual(first.scope, "api")
        self.assertEqual(first.description, "add JSON export for changelog entries")
        self.assertEqual(first.date, "2026-12-01")
        self.assertTrue(first.hash.startswith("a1b2c3d"))

    def test_fixture_breaking_commit_detected(self):
        commits = parse_log_text(FIXTURE.read_text(encoding="utf-8"))
        breaking = [c for c in commits if c.breaking]
        self.assertEqual(len(breaking), 1)
        self.assertEqual(breaking[0].type, "fix")

    def test_fixture_non_conventional_commit(self):
        commits = parse_log_text(FIXTURE.read_text(encoding="utf-8"))
        others = [c for c in commits if c.type == "other"]
        self.assertEqual(len(others), 1)
        self.assertEqual(others[0].description, "update dependencies")

    def test_empty_text_gives_no_commits(self):
        self.assertEqual(parse_log_text(""), [])
        self.assertEqual(parse_log_text("\x1e"), [])

    def test_malformed_record_skipped_not_fatal(self):
        text = "only-one-field\x1e" + "\x00".join(
            ["abc1234", "Author", "2026-12-06", "fix: ok", ""]
        )
        commits = parse_log_text(text)
        self.assertEqual(len(commits), 1)
        self.assertEqual(commits[0].type, "fix")


class TestGroupingAndRendering(unittest.TestCase):
    def test_groups_in_heading_order_not_commit_order(self):
        commits = [
            make_commit("chore: tidy up"),
            make_commit("fix: correct a typo"),
            make_commit("feat: add a thing"),
        ]
        groups = group_commits(commits)
        self.assertEqual(list(groups.keys()), ["feat", "fix", "chore"])

    def test_empty_groups_omitted(self):
        groups = group_commits([make_commit("feat: only one")])
        self.assertEqual(list(groups.keys()), ["feat"])

    def test_render_has_version_header_and_sections(self):
        commits = [
            make_commit("feat: add a thing"),
            make_commit("fix: correct a typo"),
            make_commit("update dependencies"),
        ]
        out = render_changelog(commits, "1.2.0", release_date="2026-12-06")
        self.assertIn("# Changelog", out)
        self.assertIn("## [1.2.0] - 2026-12-06", out)
        self.assertIn("### Features", out)
        self.assertIn("### Bug Fixes", out)
        self.assertIn("### Other Changes", out)
        self.assertIn("- add a thing (abc1234)", out)
        self.assertIn("- update dependencies (abc1234)", out)
        # Features section comes before Bug Fixes.
        self.assertLess(out.index("### Features"), out.index("### Bug Fixes"))

    def test_render_scope_bolded(self):
        out = render_changelog(
            [make_commit("feat(api): add JSON export")], "0.1.0", release_date="2026-12-06"
        )
        self.assertIn("- **api:** add JSON export", out)

    def test_render_breaking_flagged(self):
        out = render_changelog(
            [make_commit("feat!: change the default")], "2.0.0", release_date="2026-12-06"
        )
        self.assertIn("**BREAKING CHANGE**", out)

    def test_render_empty_commits(self):
        out = render_changelog([], "1.0.0", release_date="2026-12-06")
        self.assertIn("## [1.0.0] - 2026-12-06", out)
        self.assertIn("No commits found", out)

    def test_format_entry_short_hash(self):
        self.assertEqual(
            format_entry(make_commit("fix: typo", commit_hash="deadbeefcafe")),
            "- typo (deadbee)",
        )


class TestFixtureEndToEnd(unittest.TestCase):
    def test_build_from_fixture(self):
        out = build_changelog(fixture=FIXTURE, version="1.2.0", release_date="2026-12-06")
        self.assertIn("## [1.2.0] - 2026-12-06", out)
        for heading in (
            "### Features",
            "### Bug Fixes",
            "### Documentation",
            "### Code Refactoring",
            "### Chores",
            "### Tests",
            "### Performance Improvements",
            "### Other Changes",
        ):
            self.assertIn(heading, out)
        self.assertIn("**BREAKING CHANGE**", out)
        self.assertIn("- **api:** add JSON export for changelog entries (a1b2c3d)", out)

    def test_cli_fixture_writes_output_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "CHANGELOG.md"
            result = subprocess.run(
                [
                    sys.executable,
                    str(BASE / "changelog_gen.py"),
                    "--fixture",
                    str(FIXTURE),
                    "--version",
                    "1.2.0",
                    "--date",
                    "2026-12-06",
                    "--output",
                    str(out_path),
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            content = out_path.read_text(encoding="utf-8")
            self.assertIn("## [1.2.0] - 2026-12-06", content)
            self.assertIn("### Features", content)

    def test_cli_missing_fixture_exits_nonzero(self):
        result = subprocess.run(
            [sys.executable, str(BASE / "changelog_gen.py"), "--fixture", "no-such-file.txt"],
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("fixture not found", result.stderr)


class TestRealGitRepo(unittest.TestCase):
    """Build a small real git repo in a temp dir and run the tool on it."""

    def _make_repo(self, tmp: Path) -> Path:
        repo = tmp / "repo"
        repo.mkdir()
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        subprocess.run(
            ["git", "-C", str(repo), "config", "user.name", "Copper Consulting Agency"],
            check=True,
        )
        subprocess.run(
            ["git", "-C", str(repo), "config", "user.email", "test@example.invalid"],
            check=True,
        )
        messages = [
            "feat: add the first feature",
            "fix: correct the first bug",
            "docs: write the first docs",
            "chore: tidy the repo",
        ]
        for i, message in enumerate(messages):
            (repo / f"file{i}.txt").write_text(f"content {i}\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
            subprocess.run(
                ["git", "-C", str(repo), "commit", "-q", "-m", message],
                check=True,
                env={
                    "GIT_AUTHOR_DATE": f"2026-12-0{i + 1}T10:00:00",
                    "GIT_COMMITTER_DATE": f"2026-12-0{i + 1}T10:00:00",
                    "PATH": "/usr/bin:/bin",
                    "HOME": str(tmp),
                },
            )
        return repo

    def test_get_git_log_reads_real_repo(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = self._make_repo(Path(tmp))
            commits = get_git_log(repo)
            self.assertEqual(len(commits), 4)
            subjects = {c.subject for c in commits}
            self.assertIn("feat: add the first feature", subjects)
            self.assertIn("fix: correct the first bug", subjects)
            types = {c.type for c in commits}
            self.assertEqual(types, {"feat", "fix", "docs", "chore"})

    def test_cli_on_real_repo_writes_changelog(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = self._make_repo(Path(tmp))
            out_path = Path(tmp) / "CHANGELOG.md"
            result = subprocess.run(
                [
                    sys.executable,
                    str(BASE / "changelog_gen.py"),
                    "--repo",
                    str(repo),
                    "--version",
                    "0.1.0",
                    "--date",
                    "2026-12-06",
                    "--output",
                    str(out_path),
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            content = out_path.read_text(encoding="utf-8")
            self.assertIn("## [0.1.0] - 2026-12-06", content)
            self.assertIn("- add the first feature", content)
            self.assertIn("- correct the first bug", content)
            self.assertIn("### Features", content)
            self.assertIn("### Bug Fixes", content)

    def test_get_git_log_on_non_repo_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(RuntimeError):
                get_git_log(Path(tmp))


if __name__ == "__main__":
    unittest.main()
