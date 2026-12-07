# Proof — changelog-gen

Built by Copper Consulting Agency (Baton Rouge, LA). Built and tested
locally on December 6, 2026. Not deployed.

Environment: Python 3.12.3, git 2.43.0, Linux. Stdlib only — no pip
installs, no pytest.

## 1. Test run

Command (run from `~/workspace/portfolio/python/changelog-gen`):

```bash
python3 -m unittest discover -v
```

Actual output:

```text
test_breaking_change_footer (tests.test_changelog_gen.TestBreakingBody.test_breaking_change_footer) ... ok
test_breaking_hyphen_variant (tests.test_changelog_gen.TestBreakingBody.test_breaking_hyphen_variant) ... ok
test_commit_breaking_from_body (tests.test_changelog_gen.TestBreakingBody.test_commit_breaking_from_body) ... ok
test_no_breaking (tests.test_changelog_gen.TestBreakingBody.test_no_breaking) ... ok
test_build_from_fixture (tests.test_changelog_gen.TestFixtureEndToEnd.test_build_from_fixture) ... ok
test_cli_fixture_writes_output_file (tests.test_changelog_gen.TestFixtureEndToEnd.test_cli_fixture_writes_output_file) ... ok
test_cli_missing_fixture_exits_nonzero (tests.test_changelog_gen.TestFixtureEndToEnd.test_cli_missing_fixture_exits_nonzero) ... ok
test_empty_groups_omitted (tests.test_changelog_gen.TestGroupingAndRendering.test_empty_groups_omitted) ... ok
test_format_entry_short_hash (tests.test_changelog_gen.TestGroupingAndRendering.test_format_entry_short_hash) ... ok
test_groups_in_heading_order_not_commit_order (tests.test_changelog_gen.TestGroupingAndRendering.test_groups_in_heading_order_not_commit_order) ... ok
test_render_breaking_flagged (tests.test_changelog_gen.TestGroupingAndRendering.test_render_breaking_flagged) ... ok
test_render_empty_commits (tests.test_changelog_gen.TestGroupingAndRendering.test_render_empty_commits) ... ok
test_render_has_version_header_and_sections (tests.test_changelog_gen.TestGroupingAndRendering.test_render_has_version_header_and_sections) ... ok
test_render_scope_bolded (tests.test_changelog_gen.TestGroupingAndRendering.test_render_scope_bolded) ... ok
test_empty_text_gives_no_commits (tests.test_changelog_gen.TestParseLogText.test_empty_text_gives_no_commits) ... ok
test_fixture_breaking_commit_detected (tests.test_changelog_gen.TestParseLogText.test_fixture_breaking_commit_detected) ... ok
test_fixture_first_commit_fields (tests.test_changelog_gen.TestParseLogText.test_fixture_first_commit_fields) ... ok
test_fixture_non_conventional_commit (tests.test_changelog_gen.TestParseLogText.test_fixture_non_conventional_commit) ... ok
test_fixture_parses_to_ten_commits (tests.test_changelog_gen.TestParseLogText.test_fixture_parses_to_ten_commits) ... ok
test_malformed_record_skipped_not_fatal (tests.test_changelog_gen.TestParseLogText.test_malformed_record_skipped_not_fatal) ... ok
test_all_recognised_types (tests.test_changelog_gen.TestParseSubject.test_all_recognised_types) ... ok
test_breaking_bang (tests.test_changelog_gen.TestParseSubject.test_breaking_bang) ... ok
test_breaking_bang_with_scope (tests.test_changelog_gen.TestParseSubject.test_breaking_bang_with_scope) ... ok
test_case_insensitive_type (tests.test_changelog_gen.TestParseSubject.test_case_insensitive_type) ... ok
test_feat_with_scope (tests.test_changelog_gen.TestParseSubject.test_feat_with_scope) ... ok
test_fix_without_scope (tests.test_changelog_gen.TestParseSubject.test_fix_without_scope) ... ok
test_non_conventional_goes_to_other (tests.test_changelog_gen.TestParseSubject.test_non_conventional_goes_to_other) ... ok
test_unknown_type_goes_to_other (tests.test_changelog_gen.TestParseSubject.test_unknown_type_goes_to_other) ... ok
test_cli_on_real_repo_writes_changelog (tests.test_changelog_gen.TestRealGitRepo.test_cli_on_real_repo_writes_changelog) ... ok
test_get_git_log_on_non_repo_raises (tests.test_changelog_gen.TestRealGitRepo.test_get_git_log_on_non_repo_raises) ... ok
test_get_git_log_reads_real_repo (tests.test_changelog_gen.TestRealGitRepo.test_get_git_log_reads_real_repo) ... ok

----------------------------------------------------------------------
Ran 31 tests in 2.137s

OK
```

Result: **31 tests, all passing, exit code 0.**

Note: the first run found 0 tests because `tests/` was not a package
and `unittest discover` did not descend into it; adding an empty
`tests/__init__.py` fixed that. The first full run then had 3
failures, all from one fixture-data bug — the `BREAKING CHANGE:`
footer had been placed in the commit *subject* instead of the
*body* — plus a parser hardening fix (parse only the subject's
first line). Both were fixed and the suite re-run green, as shown
above.

## 2. Demo run — real CHANGELOG.md generated from the fixture

Command (run from `~/workspace/portfolio/python/changelog-gen`):

```bash
python3 changelog_gen.py --fixture fixtures/sample-git-log.txt --version 1.2.0 --date 2026-12-06 --output CHANGELOG.md
```

Actual output:

```text
Wrote CHANGELOG.md
```

Exit code: 0. The generated file is `CHANGELOG.md` in this directory;
its full contents:

```markdown
# Changelog

## [1.2.0] - 2026-12-06

### Features

- **api:** add JSON export for changelog entries (a1b2c3d)
- support --date flag for release headers (b2c3d4e)

### Bug Fixes

- **parser:** handle commit subjects without a scope (c3d4e5f)
- change default output file to CHANGELOG.md (d4e5f6a)
  - **BREAKING CHANGE**

### Performance Improvements

- avoid re-reading the log file for each group (d0e1f2a)

### Code Refactoring

- split log parsing from changelog rendering (f6a7b8c)

### Documentation

- document the fixture format in the README (e5f6a7b)

### Tests

- add fixture-based rendering test (c9d0e1f)

### Chores

- bump version to 1.2.0 (a7b8c9d)

### Other Changes

- update dependencies (b8c9d0e)
```

The real-git path is covered by the tests
(`TestRealGitRepo.test_cli_on_real_repo_writes_changelog` and
`test_get_git_log_reads_real_repo`), which build a real git repo in a
temp directory, commit four conventional commits, and run the tool
against it.

## 3. Container sweep — December 6, 2026

Standing owner rules checked against the whole tree:

- **Ollama audit:** `grep -rniE 'ollama|11434|localhost' .` returned
  **no matches**. This repo has no AI at all — no model backend, no
  local server, no network access. Nothing changed for this rule.
- **Docker / Podman by default:** added `Dockerfile`
  (`python:3.12-slim`, copies `changelog_gen.py` and `fixtures/`,
  stdlib-only so nothing to install, no secrets or keys in the file
  or image). The same file serves both engines; the README documents
  both `docker build/run` and `podman build/run` commands, with
  container use first and native Python second. No `compose.yaml`
  (single script).

Verification re-run the same day (Python 3.12.3, git 2.43.0):

```bash
python3 -m unittest discover -v
```

Result: **31 tests, all passing, exit code 0** (10.193s).

Image-build status: **NOT build-verified.** `which docker podman`
found no container engine on this machine, so the image was not
built and no container run was executed. The Dockerfile and the
documented commands are untested until an engine is available.

## Reproduce

```bash
cd ~/workspace/portfolio/python/changelog-gen
python3 -m unittest discover -v
python3 changelog_gen.py --fixture fixtures/sample-git-log.txt --version 1.2.0 --date 2026-12-06 --output CHANGELOG.md
```
