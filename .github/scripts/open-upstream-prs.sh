#!/usr/bin/env bash
# Opens or refreshes the pull request that moves the Containerfile's pins.
#
# All pins share one PR: each moved pin also bumps example versions, so separate
# PRs would conflict with each other.

# "grep -q" can kill the command feeding it, which pipefail reports as a failure.
# shellcheck disable=SC2143

set -euo pipefail

# This commits and force-pushes, so it only runs on a CI runner.
[[ -n "${CI:-}" ]] || { echo "Run this from the upstream-versions workflow." >&2; exit 1; }

bot_email="github-actions[bot]@users.noreply.github.com"
branch="upstream-versions"
title="Update pinned upstream versions"
paths=(src/.devcontainer/Containerfile examples/src)
base="$(git rev-parse HEAD)"
status=0

git config user.name "github-actions[bot]"
git config user.email "$bot_email"

# A pin that could not be checked fails the run, but only after the pins that
# did move have been submitted.
changes="$(.github/scripts/check-upstream-versions.py)" || status=1
if [[ -z "$changes" ]]; then
    echo "No pins moved."
    exit "$status"
fi
echo "$changes"

if git fetch --quiet origin "$branch" 2>/dev/null; then
    open="$(gh pr list --head "$branch" --state open --json number --jq length)"
    # Never overwrite a fix that someone pushed to an open PR.
    if [[ "$open" != "0" && -n "$(git log --format=%ae "${base}..FETCH_HEAD" | grep -vxF "$bot_email")" ]]; then
        echo "::warning::${branch} has manual commits; merge or close its PR to resume updates."
        exit "$status"
    fi
    # Nothing new since the last run, whether that PR is still open or was closed.
    # An open one is still rebuilt if main touched the same files, as it may now
    # conflict. A branch with no PR means creation failed last time, so carry on.
    if git diff --quiet FETCH_HEAD -- "${paths[@]}" \
        && { [[ "$open" == "0" ]] || git diff --quiet "$base" FETCH_HEAD^ -- "${paths[@]}"; } \
        && [[ -n "$(gh pr list --head "$branch" --state all --json headRefOid --jq '.[].headRefOid' \
            | grep -xF "$(git rev-parse FETCH_HEAD)")" ]]; then
        echo "Already submitted."
        exit "$status"
    fi
fi

# shellcheck disable=SC2016 # the backticks are Markdown
body="$(printf 'Pinned upstream versions moved:\n\n```\n%s\n```\n\nCI does not build the images. Run `make fullbuild` on this branch before merging, and `make fullpush` after.' \
    "$changes")"

git checkout --quiet -B "$branch"
git add -- "${paths[@]}"
git commit --quiet -m "$title" -m "$changes"
git push --quiet --force origin "$branch"

if [[ "$(gh pr list --head "$branch" --state open --json number --jq length)" == "0" ]]; then
    gh pr create --base main --head "$branch" --title "$title" --body "$body"
else
    gh pr edit "$branch" --body "$body"
fi

# Pushes made with GITHUB_TOKEN do not trigger workflows; dispatches do.
gh workflow run validate-templates.yml --ref "$branch"

exit "$status"
