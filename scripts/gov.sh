#!/usr/bin/env bash
# Governance helper: runs one capability of the owner's private governance
# tooling (documentation/process/GOVERNANCE_TOOLING.md).
#
# Usage: scripts/gov.sh <capability> [args...]
#   capability: obs-check | committee | story-create | story-state | meeting
#
# The Makefile passes GOV_DIR and the command of each capability from the
# git-ignored .governance.mk. Nothing here names or prints the tooling's location.
set -euo pipefail

refuse() {
  echo "event=gov_refused capability=${capability:-none} reason=$1" >&2
  exit 2
}

capability="${1:-}"
[ -n "$capability" ] || refuse missing_capability
shift

case "$capability" in
  obs-check)    command="${GOV_OBS_CHECK:-}" ;;
  committee)    command="${GOV_COMMITTEE:-}" ;;
  story-create) command="${GOV_STORY_CREATE:-}" ;;
  story-state)  command="${GOV_STORY_STATE:-}" ;;
  meeting)      command="${GOV_MEETING:-}" ;;
  *) refuse unknown_capability ;;
esac

[ -n "${GOV_DIR:-}" ] || refuse no_governance_mk
[ -d "$GOV_DIR" ] || refuse governance_dir_missing
[ -n "$command" ] || refuse capability_not_configured

export OP_PROJECT="${OP_PROJECT:-areopagus}"
export AREOPAGUS_ROOT
AREOPAGUS_ROOT="$(cd "$(dirname "$0")/.." && pwd)"

cd "$GOV_DIR"
# The command comes from the owner's private .governance.mk; it is split on
# spaces on purpose (a program and its fixed arguments).
if [ "$capability" = obs-check ]; then
  # The probe id is generated here, not by the tooling, and the answer must
  # echo it within an outer timeout (A2 plan §3.3.5, §13 C3).
  # shellcheck disable=SC2086
  exec python3 "$AREOPAGUS_ROOT/scripts/gov_probe.py" -- $command "$@"
fi
# shellcheck disable=SC2086
exec $command "$@"
