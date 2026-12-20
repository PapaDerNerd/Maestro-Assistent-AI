#!/usr/bin/env bash
# Run in a clean checkout of the default branch. Never force-push.
set -euo pipefail
tag=${1:?release tag required}
[[ $tag =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]]
[[ $(git branch --show-current) == ai-web-v1 && -z $(git status --porcelain) ]]
version=${tag#v}
commit=$(git rev-parse --verify "refs/tags/$tag^{commit}")
git show "$commit:zustand.py" | grep -Fx "VERSION = \"$version\""
branch="refs/remotes/origin/release/ai-$version"
target=$commit
files=(.github/workflows/publish-ai.yml RELEASE.md "update-$version.zip")
if git show-ref --verify --quiet "$branch"; then
  target=$(git rev-parse "$branch")
  git merge-base --is-ancestor "$commit" "$target" || {
    echo 'Release branch does not contain the published tag.' >&2
    exit 1
  }
  # Only packaging files may differ from the actual release.
  git diff --exit-code --name-only "$commit" "$target" -- . \
    ":(exclude)${files[0]}" ":(exclude)${files[1]}" ":(exclude)${files[2]}"
fi
if git merge-base --is-ancestor "$target" HEAD; then
  echo "$tag is already included."
  exit 0
fi
git config user.name 'github-actions[bot]'
git config user.email '41898282+github-actions[bot]@users.noreply.github.com'
git merge --no-ff --no-commit "$target"
for file in "${files[@]}"; do
  if ! git diff --quiet "$commit" "$target" -- "$file"; then
    git restore --source=HEAD --staged --worktree -- "$file"
  fi
done
git show :zustand.py | grep -Fx "VERSION = \"$version\""
git commit -m "Merge $tag into ai-web-v1"
git push origin HEAD:refs/heads/ai-web-v1
