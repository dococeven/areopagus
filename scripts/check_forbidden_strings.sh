#!/usr/bin/env bash
# forbidden-strings check (pre-commit hook and manual use).
#
# Usage: scripts/check_forbidden_strings.sh FILE...
#
# Reads the private, git-ignored list `.forbidden-strings` at the repository
# root: one string per line, matched case-insensitively as fixed text; blank
# lines and lines starting with `#` are ignored. Fails closed when the list is
# missing or empty. Prints file:line of each match, never the matched text, so
# the list does not leak into logs.
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
list="${FORBIDDEN_STRINGS_LIST:-$root/.forbidden-strings}"

if [ ! -f "$list" ]; then
  echo "event=forbidden_strings_refused reason=list_missing (create the private .forbidden-strings)" >&2
  exit 2
fi

patterns="$(mktemp)"
trap 'rm -f "$patterns"' EXIT
grep -v -E '^[[:space:]]*(#|$)' "$list" > "$patterns" || true
if [ ! -s "$patterns" ]; then
  echo "event=forbidden_strings_refused reason=list_empty" >&2
  exit 2
fi

status=0
for file in "$@"; do
  [ -f "$file" ] || continue
  case "$file" in
    .forbidden-strings|*/.forbidden-strings) continue ;;
  esac
  if lines="$(grep -n -i -F -f "$patterns" -- "$file" | cut -d: -f1)"; then
    for line in $lines; do
      echo "forbidden string: $file:$line" >&2
    done
    status=1
  fi
done
exit "$status"
