# changelog-gen

A stdlib-only Python tool that generates a `CHANGELOG.md` from a git
repository's history of conventional commits.

Built by Copper Consulting Agency (Baton Rouge, LA) as a portfolio
product. Built and tested locally — **not deployed**.

## What it does

- Reads a real git repository's log (`git log`) or a bundled sample
  git-log fixture file.
- Parses conventional commits — `feat`, `fix`, `docs`, `chore`,
  `style`, `refactor`, `perf`, `test`, `build`, `ci`, `revert` — with
  optional scopes, e.g. `feat(api): add JSON export`.
- Groups entries by type under a version header
  (`## [1.2.0] - 2026-12-06`), in a fixed display order.
- Flags breaking changes: a `!` after the type/scope
  (`fix!: ...`) or a `BREAKING CHANGE:` / `BREAKING-CHANGE:` footer
  in the commit body.
- Puts commits that do not follow the conventional format under
  "Other Changes" instead of dropping them.
- Writes the result to a file (`--output`) or prints it to stdout.

## Requirements

- Docker or Podman (default — see "Run with a container" below), or
- Python 3.12 (uses only the standard library — no pip installs) and
  `git` on `PATH` (only needed for the `--repo` mode, not the fixture)

## Run with a container (default)

The same `Dockerfile` serves both Docker and Podman. No secrets or
keys are used or baked into the image.

```bash
# Build the image
docker build -t changelog-gen .
# or
podman build -t changelog-gen .

# From the bundled sample git-log fixture (no git repo needed).
# Mount the current directory so the output file lands here.
docker run --rm -v "$PWD:/work" -w /work changelog-gen \
    python3 changelog_gen.py --fixture fixtures/sample-git-log.txt \
    --version 1.2.0 --output CHANGELOG.md
# or
podman run --rm -v "$PWD:/work" -w /work changelog-gen \
    python3 changelog_gen.py --fixture fixtures/sample-git-log.txt \
    --version 1.2.0 --output CHANGELOG.md

# From a real git repository (mount the repo you want to read)
docker run --rm -v "$PWD:/work" -w /work changelog-gen \
    python3 changelog_gen.py --repo /work --version 0.3.0 \
    --output CHANGELOG.md
```

The image's entrypoint is the tool itself, so `docker run --rm
changelog-gen --help` shows all options.

## Run natively (alternative)

From this directory, with Python 3.12 installed:

```bash
# From the bundled sample git-log fixture (no git repo needed)
python3 changelog_gen.py --fixture fixtures/sample-git-log.txt \
    --version 1.2.0 --date 2026-12-06 --output CHANGELOG.md

# From a real git repository
python3 changelog_gen.py --repo /path/to/repo --version 0.3.0 \
    --output CHANGELOG.md

# Print to stdout instead of writing a file
python3 changelog_gen.py --repo . --version 0.3.0

# Show all options
python3 changelog_gen.py --help
```

### Options

| Flag | Default | Meaning |
| --- | --- | --- |
| `--repo PATH` | `.` | Git repository to read |
| `--fixture FILE` | — | Sample git-log file to read instead of a repo |
| `--output FILE` | — | Write the changelog here (default: stdout) |
| `--version VERSION` | `Unreleased` | Version label for the header |
| `--date YYYY-MM-DD` | today | Release date for the header |
| `--title TITLE` | `Changelog` | Top-level heading |

Exit codes: `0` on success, `1` when `git log` fails (e.g. not a
repository, or a repository with no commits yet), `2` when the repo
or fixture path does not exist.

## Fixture format

`fixtures/sample-git-log.txt` holds 10 sample commits in the same
NUL/RS-delimited format the tool reads from `git log`
(`%H`, author, short date, subject, body — fields separated by NUL,
records separated by RS). The parser is shared between the live-git
path and the fixture path, so the fixture exercises the real code.
The sample commits are invented sample data for demonstration only;
they are not project history and not client work.

## How to test it

Stdlib `unittest` only — no pytest, no pip installs:

```bash
python3 -m unittest discover -v
```

The suite (31 tests) covers subject parsing, breaking-change
detection (both `!` and body footer), grouping and rendering order,
the fixture end to end, CLI behaviour, and — importantly — a real
git repository: the tests create a small git repo in a temp directory,
make four conventional commits, and run the tool against it.

## Project layout

```text
changelog-gen/
├── changelog_gen.py              # the tool (stdlib only)
├── Dockerfile                    # container image (Docker and Podman)
├── fixtures/
│   └── sample-git-log.txt        # 10 sample commits, git-log format
├── tests/
│   ├── __init__.py
│   └── test_changelog_gen.py     # 31 stdlib unittest tests
├── CHANGELOG.md                  # demo output, generated from the fixture
├── PROOF.md                      # actual test + demo terminal output
└── README.md                     # this file
```

## Status

Built and tested locally on Python 3.12.3 / git 2.43.0 (December 6,
2026). Not deployed anywhere; there is no hosted version and no
release history beyond the sample fixture. See `PROOF.md` for the
actual test run and demo output.
