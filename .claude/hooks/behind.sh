#!/bin/sh
# ABOUTME: At the start of a session, tells Claude how far this clone is behind `main` on GitHub.
# ABOUTME: It only says so: it changes no file and no branch, and never keeps a session from starting.

top=$(git rev-parse --show-toplevel 2>/dev/null) || exit 0
cd "$top" || exit 0

# Nothing may wait for an answer: no password, no unknown host key, no network that is not there.
export GIT_TERMINAL_PROMPT=0
GIT_SSH_COMMAND="${GIT_SSH_COMMAND:-$(git config core.sshCommand || echo ssh)} -o BatchMode=yes -o ConnectTimeout=5"
export GIT_SSH_COMMAND

if ! git fetch --quiet origin main 2>/dev/null; then
    echo "Session start check: GitHub did not answer, so whether this clone is up to date is unknown. Say so in one sentence."
    exit 0
fi

behind=$(git rev-list --count HEAD..origin/main 2>/dev/null) || exit 0
[ "$behind" -gt 0 ] || exit 0

branch=$(git symbolic-ref --quiet --short HEAD || echo "no branch")
echo "Session start check: this clone ($top, on $branch) is $behind commit(s) behind origin/main. The latest:"
git log --no-merges -5 --format='  - %s (%an)' HEAD..origin/main
if [ "$branch" = main ]; then
    echo "Say so in one sentence, and offer to update before starting: git pull --ff-only, then uv sync."
else
    echo "Say so in one sentence. Do not switch branch, merge or rebase unless asked to."
fi
exit 0
