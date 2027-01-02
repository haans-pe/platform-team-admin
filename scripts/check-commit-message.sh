#!/bin/bash
# Checks that a commit message follows the commit conventions.
# Run by pre-commit, which passes the path of the file with the message.
set -euo pipefail

PATTERN='^(build|chore|ci|docs|feat|fix|perf|refactor|revert|style|test)(\([a-z0-9-]+\))?!?: .+$'

# Git writes the message of a merge commit itself.
if git rev-parse -q --verify MERGE_HEAD >/dev/null; then
    exit 0
fi

# The subject is the first line that is not empty and not a comment.
subject=$(grep -v -m1 -E '^(#|[[:space:]]*$)' "$1" || true)

if [[ "$subject" =~ $PATTERN ]]; then
    exit 0
fi

cat >&2 <<EOF
Invalid commit message: "$subject"

Use:   type(scope): message   or   type: message
Types: build, chore, ci, docs, feat, fix, perf, refactor, revert, style, test
Scope: optional; lowercase letters, numbers and hyphens

Examples:
  feat(auth): add OAuth2 login support
  fix(database): resolve connection pool leak
  docs: update installation guide
  refactor(api): simplify endpoint handlers
EOF
exit 1
