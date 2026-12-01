#!/usr/bin/env bash
set -euo pipefail

test -f dist/index.html
source_commit=$(git rev-parse HEAD)
main_ref=$(git ls-remote --exit-code origin refs/heads/main)
if [[ ${main_ref%%$'\t'*} != "$source_commit" ]]; then
  echo "The main branch advanced while this release was building."
  exit 0
fi

temporary_directory=$(mktemp -d)
release_checkout=$temporary_directory/release
trap 'git worktree remove --force "$release_checkout" >/dev/null 2>&1 || true; rm -rf "$temporary_directory"' EXIT

git worktree add --detach "$release_checkout" HEAD
published_ref=$(git ls-remote origin refs/heads/site-dist)
if [[ -n "$published_ref" ]]; then
  git -C "$release_checkout" fetch origin refs/heads/site-dist
  git -C "$release_checkout" switch --detach FETCH_HEAD
  git -C "$release_checkout" rm -r --quiet --ignore-unmatch .
else
  git -C "$release_checkout" switch --orphan site-dist
fi

cp -a dist/. "$release_checkout/"
git -C "$release_checkout" add --all
commit=(git -C "$release_checkout" -c 'user.name=github-actions[bot]' -c 'user.email=41898282+github-actions[bot]@users.noreply.github.com' commit)
"${commit[@]}" --allow-empty -m "Build Vemo Journal from $source_commit"
artifact_commit=$(git -C "$release_checkout" rev-parse HEAD)
printf '{"source":"%s","artifact":"%s"}\n' "$source_commit" "$artifact_commit" > "$release_checkout/release.json"
git -C "$release_checkout" add release.json
"${commit[@]}" -m "Publish Vemo Journal from $source_commit"
git -C "$release_checkout" push origin HEAD:refs/heads/site-dist
