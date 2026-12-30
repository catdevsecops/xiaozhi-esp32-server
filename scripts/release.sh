#!/usr/bin/env bash
#
# release.sh — cut a fork release tagged (semver)-(calver).
#
#   semver = the latest release tag from the upstream (xinnan-tech) repo.
#   calver = today's date, compact YYYYMMDD.
#   => tag is v<semver>-<YYYYMMDD>, e.g. v0.9.9-20261230.
#
# The changelog summarises everything this fork carries on top of that
# upstream release, i.e. `git log upstream/v<semver>..HEAD`.
#
# This is a MANUAL process on purpose: it only prepares and prints the tag,
# changelog, and commands — it does not push anything unless you pass --push.
# That keeps CI/automation untouched; you stay in control of what ships.
#
# Usage:
#   scripts/release.sh                 # dry-run: print tag + changelog + next steps
#   scripts/release.sh --push          # create the tag/release after confirmation
#   scripts/release.sh --semver 0.9.9  # pin semver instead of auto-detecting upstream
#
# Requirements: git, and (for --push / upstream auto-detect) the `gh` CLI
# authenticated against this repo.

set -euo pipefail

UPSTREAM_REPO="xinnan-tech/xiaozhi-esp32-server"
UPSTREAM_REMOTE="upstream"
PUSH=0
SEMVER=""

while [ $# -gt 0 ]; do
  case "$1" in
    --push) PUSH=1 ;;
    --semver) SEMVER="${2:-}"; shift ;;
    -h|--help) grep '^#' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown arg: $1" >&2; exit 2 ;;
  esac
  shift
done

# 1. Resolve the upstream semver (latest release tag) unless pinned.
if [ -z "$SEMVER" ]; then
  echo "Detecting latest upstream release from $UPSTREAM_REPO ..." >&2
  SEMVER="$(gh release view --repo "$UPSTREAM_REPO" --json tagName --jq '.tagName' 2>/dev/null | sed 's/^v//')"
  if [ -z "$SEMVER" ]; then
    echo "ERROR: could not detect upstream release. Pin it with --semver X.Y.Z" >&2
    exit 1
  fi
fi
UPSTREAM_TAG="v${SEMVER}"

# 2. Build the calver + full tag.
CALVER="$(date -u +%Y%m%d)"
TAG="v${SEMVER}-${CALVER}"

# 3. Make sure we have the upstream ref to diff against.
if git rev-parse -q --verify "${UPSTREAM_REMOTE}/${UPSTREAM_TAG}" >/dev/null 2>&1; then
  BASE="${UPSTREAM_REMOTE}/${UPSTREAM_TAG}"
elif git rev-parse -q --verify "refs/tags/${UPSTREAM_TAG}" >/dev/null 2>&1; then
  BASE="refs/tags/${UPSTREAM_TAG}"
else
  echo "Fetching ${UPSTREAM_TAG} from '${UPSTREAM_REMOTE}' remote ..." >&2
  git fetch "${UPSTREAM_REMOTE}" "refs/tags/${UPSTREAM_TAG}:refs/tags/${UPSTREAM_TAG}" >/dev/null 2>&1 \
    || { echo "ERROR: could not fetch ${UPSTREAM_TAG}. Is the '${UPSTREAM_REMOTE}' remote set?" >&2; exit 1; }
  BASE="refs/tags/${UPSTREAM_TAG}"
fi

# 4. Summarise this fork's divergence from the upstream release.
CHANGELOG="$(git log --no-merges --pretty='- %s' "${BASE}..HEAD")"
[ -n "$CHANGELOG" ] || CHANGELOG="- (no fork commits on top of ${UPSTREAM_TAG})"

cat <<EOF

  Release tag : ${TAG}
  Upstream    : ${UPSTREAM_TAG}  (semver base)
  Calver      : ${CALVER}
  Base ref    : ${BASE}

  Changelog (fork changes since ${UPSTREAM_TAG}):
${CHANGELOG}

EOF

if [ "$PUSH" -eq 0 ]; then
  cat <<EOF
Dry run. To cut the release:
  scripts/release.sh --push
or manually:
  git tag -a ${TAG} -m "Release ${TAG}"
  git push origin ${TAG}
  gh release create ${TAG} --title "${TAG}" --notes "...changelog above..."

EOF
  exit 0
fi

# 5. --push: confirm, then tag + release.
printf 'Create and push tag %s and a GitHub release? [y/N] ' "$TAG"
read -r reply
case "$reply" in
  y|Y) ;;
  *) echo "Aborted."; exit 0 ;;
esac

git tag -a "$TAG" -m "Release ${TAG}"
git push origin "$TAG"
gh release create "$TAG" --title "$TAG" --notes "Fork changes since ${UPSTREAM_TAG}:

${CHANGELOG}"
echo "Done: ${TAG} pushed and released."
