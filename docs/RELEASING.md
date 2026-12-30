# Releasing this fork

This fork publishes releases tagged **`(semver)-(calver)`**:

- **semver** — the latest release approved upstream (`xinnan-tech/xiaozhi-esp32-server`),
  e.g. `0.9.9`. It tracks what upstream baseline this fork is built on.
- **calver** — the date of *our* release, compact `YYYYMMDD`, e.g. `20261230`.

So a release tag looks like **`v0.9.9-20261230`**.

The `-calver` suffix also disambiguates our derived releases from upstream's own
tags (both would otherwise be `v0.9.9`).

## Changelog

Each release's notes summarise the **most important changes this fork carries on
top of the upstream baseline** — i.e. the commits in `upstream/v<semver>..HEAD`.
Keep it to the meaningful deltas (chart, providers, CI), not every commit.

## Cutting a release (manual)

The process is intentionally manual so it interferes as little as possible with
the upstream project's own flow. A helper prepares everything and prints it; it
pushes nothing unless you ask.

```bash
# 1. Dry run — detects the upstream semver, builds the tag, and prints the
#    changelog of this fork's divergence. Nothing is created.
scripts/release.sh

# 2. Cut it — creates the annotated tag, pushes it, and opens a GitHub release
#    with the changelog. Prompts for confirmation first.
scripts/release.sh --push

# Pin the semver instead of auto-detecting upstream:
scripts/release.sh --semver 0.9.9
```

Requirements: the `upstream` git remote pointing at the upstream repo, and the
`gh` CLI authenticated (used to read the upstream latest release and to open the
GitHub release).

## What happens on the image build

Pushing a tag that matches `v<semver>` or `v<semver>-<YYYYMMDD>` triggers
`.github/workflows/docker-image.yml`, which tags the images with the full
version — e.g. `ghcr.io/<repo>:server_0.9.9-20261230` (plus `server_latest`).
Plain upstream-style `v<semver>` tags still work unchanged.
