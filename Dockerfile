# changelog-gen — container image
#
# Stdlib-only Python tool: no dependencies to install, no secrets,
# no keys, no network access at runtime. The same Dockerfile serves
# both Docker and Podman.
#
# Build (Docker):
#   docker build -t changelog-gen .
# Build (Podman):
#   podman build -t changelog-gen .
#
# Run (Docker):
#   docker run --rm -v "$PWD:/work" -w /work changelog-gen \
#       python3 changelog_gen.py --fixture fixtures/sample-git-log.txt \
#       --version 1.2.0 --output CHANGELOG.md
# Run (Podman):
#   podman run --rm -v "$PWD:/work" -w /work changelog-gen \
#       python3 changelog_gen.py --fixture fixtures/sample-git-log.txt \
#       --version 1.2.0 --output CHANGELOG.md

FROM python:3.12-slim

WORKDIR /app

COPY changelog_gen.py .
COPY fixtures/ fixtures/

ENTRYPOINT ["python3", "changelog_gen.py"]
