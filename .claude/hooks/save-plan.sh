#!/usr/bin/env bash
# Claude Code PostToolUse hook for ExitPlanMode: saves the approved session plan
# as a draft dossier under documentation/reviews/, so the plan can be completed
# and sent to the committee (documentation/process/STORY_WORKFLOW.md).
#
# Input: the hook's JSON on stdin (tool_input.plan, session_id).
# Never overwrites an existing file. Never fails the session: errors are printed
# to stderr and the hook exits 0.
set -uo pipefail

root="${CLAUDE_PROJECT_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}"

HOOK_INPUT="$(cat)" python3 - "$root" <<'PY' || echo "save-plan: not saved" >&2
import datetime
import json
import os
import pathlib
import re
import sys

root = pathlib.Path(sys.argv[1])
event = json.loads(os.environ.get("HOOK_INPUT") or "{}")
plan = (event.get("tool_input") or {}).get("plan") or ""
if not plan.strip():
    sys.exit(0)
session = re.sub(r"[^0-9a-f]", "", str(event.get("session_id", "")).lower())[:8] or "session"
date = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
target = root / "documentation" / "reviews" / f"{date}-session-{session}-plan.md"
if target.exists():
    print(f"save-plan: {target.name} exists, not overwritten", file=sys.stderr)
    sys.exit(0)
target.parent.mkdir(parents=True, exist_ok=True)
body = plan.rstrip("\n")
target.write_text(
    f"<!-- Draft dossier saved from a Claude Code session plan. Complete it from "
    f"documentation/templates/TEMPLATE_plan_dossier.md before any review. -->\n\n"
    f"{body}\n\n## Verdict\n\n"
    f"**Verdict**: `PASSED | REJECTED | INCONCLUSIVE` · **Date**: YYYY-MM-DD · "
    f"**Committee session**: `<8 hex>` · **Meeting**: `meeting#<n>`\n\n"
    f"**Blockers**:\n\n**Owner decision**:\n\n**Waiver**:\n",
    encoding="utf-8",
)
print(f"save-plan: saved {target.relative_to(root)}", file=sys.stderr)
PY
exit 0
