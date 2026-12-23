#!/usr/bin/env python3
"""Guardrail gate: judges a pull request with the applicable and the candidate policy.

Story A2 (plan §3.3.2 and §13 C1, C9). Standard library only.

- **Applicable**: the evaluator and policy of the PR's base commit (``BASE_SHA``).
- **Candidate**: the evaluator and policy of the PR's head commit (``HEAD_SHA``).

Both are extracted with ``git archive`` from their own commit, never taken from the
checked-out tree, which on a ``pull_request`` event is the synthetic merge commit
(``GITHUB_SHA``). Each evaluator is called only with the interface frozen at A1
(``40194c95b1d33185006706ad63598267adb45293``): ``--policy``, ``--repo`` and the
environment variables ``PR_TITLE``, ``PR_BODY``, ``PR_LABELS``, ``BASE_SHA``,
``HEAD_SHA``. Changing that interface takes two PRs (plan §3.3.2).

Outcome of one evaluation:

- ``PASS``: exit 0 and a complete result set: exactly one well-formed
  ``guardrail=<rule> result=pass`` line for each of G1-G6, no other ``guardrail=``
  line (no unknown, duplicate or malformed rule);
- ``FAIL``: exit 1 and at least one well-formed ``result=fail`` line;
- ``ERROR``: anything else (an incomplete or invalid result set with exit 0, exit 2
  or another code, a crash, a timeout, a missing evaluator or policy, a failed or
  timed-out extraction).

The set G1-G6 is part of A1's interface: changing it takes two PRs. The gate passes
if and only if exactly two evaluations, applicable and candidate, are ``PASS``. It exits 0 on pass, 1
otherwise. The step summary is written by the gate, best effort: a failure to write
it never changes the exit code.
"""

from __future__ import annotations

import argparse
import dataclasses
import io
import os
import re
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

EVALUATOR = "scripts/guardrails.py"
POLICY = ".github/guardrails/policy.toml"
EXTRACTED = (".github/guardrails", "scripts")
INPUTS = ("PR_TITLE", "PR_BODY", "PR_LABELS", "BASE_SHA", "HEAD_SHA")
DEFAULT_TIMEOUT = float(os.environ.get("GUARDRAILS_TIMEOUT", "120"))
EXPECTED_RULES = ("G1", "G2", "G3", "G4", "G5", "G6")
SIDES = ("applicable", "candidate")
SHA = re.compile(r"^[0-9a-f]{40}$")
RESULT_LINE = re.compile(r"^guardrail=(?P<rule>\S+) result=(?P<result>pass|fail) detail=(?P<detail>.*)$")


@dataclasses.dataclass
class Evaluation:
    side: str
    sha: str
    outcome: str
    exit_code: int | None
    reason: str = ""
    stdout: str = ""

    def results(self) -> list[tuple[str, str, str]]:
        found = []
        for line in self.stdout.splitlines():
            match = RESULT_LINE.match(line)
            if match:
                found.append((match["rule"], match["result"], match["detail"]))
        return found


def result_set(stdout: str) -> tuple[list[tuple[str, str]], bool]:
    """The (rule, result) pairs of the output, and whether every ``guardrail=`` line is well formed."""
    pairs, well_formed = [], True
    for line in stdout.splitlines():
        if not line.startswith("guardrail="):
            continue
        match = RESULT_LINE.match(line)
        if match is None:
            well_formed = False
        else:
            pairs.append((match["rule"], match["result"]))
    return pairs, well_formed


def classify(exit_code: int, stdout: str) -> tuple[str, str]:
    pairs, well_formed = result_set(stdout)
    rules = [rule for rule, _ in pairs]
    if exit_code == 1 and any(result == "fail" for _, result in pairs):
        return "FAIL", ""
    if exit_code != 0:
        return "ERROR", f"exit_{exit_code}"
    if not well_formed:
        return "ERROR", "malformed_result"
    if sorted(rules) != sorted(set(rules)):
        return "ERROR", "duplicate_rule"
    if set(rules) - set(EXPECTED_RULES):
        return "ERROR", "unknown_rule"
    if set(rules) != set(EXPECTED_RULES):
        return "ERROR", "incomplete_results"
    if any(result != "pass" for _, result in pairs):
        return "ERROR", "inconsistent_output"
    return "PASS", ""


def combine(evaluations: list[tuple[str, str]]) -> bool:
    """Pass if and only if there are exactly the two sides, each once, both ``PASS``."""
    sides = [side for side, _ in evaluations]
    return sorted(sides) == sorted(SIDES) and all(outcome == "PASS" for _, outcome in evaluations)


def extract(repo: Path, sha: str, target: Path, timeout: float = DEFAULT_TIMEOUT) -> None:
    """Extract the evaluator and policy directories of one commit into ``target``."""
    archive = subprocess.run(
        ["git", "-C", str(repo), "archive", "--format=tar", sha, *EXTRACTED],
        capture_output=True,
        check=True,
        timeout=timeout,
    ).stdout
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(target, filter="data")


def run_evaluation(side: str, sha: str, repo: Path, env: dict[str, str], workdir: Path, timeout: float) -> Evaluation:
    target = workdir / side
    target.mkdir(parents=True)
    try:
        extract(repo, sha, target, timeout)
    except subprocess.TimeoutExpired:
        return Evaluation(side, sha, "ERROR", None, "extraction_timeout")
    except (subprocess.CalledProcessError, tarfile.TarError, OSError):
        return Evaluation(side, sha, "ERROR", None, f"no_{side}_policy")
    evaluator, policy = target / EVALUATOR, target / POLICY
    if not policy.is_file():
        return Evaluation(side, sha, "ERROR", None, f"no_{side}_policy")
    if not evaluator.is_file():
        return Evaluation(side, sha, "ERROR", None, f"no_{side}_evaluator")
    child_env = {k: v for k, v in env.items() if k != "GITHUB_STEP_SUMMARY"}
    try:
        proc = subprocess.run(
            [sys.executable, str(evaluator), "--policy", str(policy), "--repo", str(repo)],
            env=child_env,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        out = exc.stdout.decode() if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        return Evaluation(side, sha, "ERROR", None, "timeout", out)
    outcome, reason = classify(proc.returncode, proc.stdout)
    return Evaluation(side, sha, outcome, proc.returncode, reason, proc.stdout)


def _cell(text: str) -> str:
    """Text safe inside one Markdown table cell."""
    return text.replace("\\", "\\\\").replace("|", "\\|").replace("\r", " ").replace("\n", " ").replace("<", "&lt;")


def write_summary(path: str, evaluations: list[Evaluation], passed: bool) -> None:
    lines = [f"## Guardrail gate: {'PASS' if passed else '**FAIL**'}\n"]
    for ev in evaluations:
        lines.append(f"\n### {ev.side} (`{ev.sha[:12]}`): {ev.outcome} {ev.reason}\n\n")
        lines.append("| Rule | Result | Detail |\n|---|---|---|\n")
        for rule, result, detail in ev.results():
            lines.append(f"| {_cell(rule)} | {'pass' if result == 'pass' else '**fail**'} | {_cell(detail.strip(chr(34)))} |\n")
    with open(path, "a", encoding="utf-8") as handle:
        handle.writelines(lines)


def gate(repo: Path, env: dict[str, str], timeout: float = DEFAULT_TIMEOUT) -> tuple[bool, list[Evaluation]]:
    missing = [name for name in INPUTS if name not in env and name not in ("PR_BODY", "PR_LABELS")]
    base, head = env.get("BASE_SHA", ""), env.get("HEAD_SHA", "")
    problem = ""
    if missing:
        problem = "missing_input"
    elif not (SHA.match(base) and SHA.match(head)):
        problem = "sha_not_full"
    elif env.get("GITHUB_SHA") and env["GITHUB_SHA"] in (base, head):
        problem = "merge_commit_used"
    if problem:
        print(f"event=guardrails_refused reason={problem}")
        return False, [Evaluation(side, sha, "ERROR", None, problem) for side, sha in (("applicable", base), ("candidate", head))]
    with tempfile.TemporaryDirectory() as tmp:
        evaluations = [
            run_evaluation("applicable", base, repo, env, Path(tmp), timeout),
            run_evaluation("candidate", head, repo, env, Path(tmp), timeout),
        ]
    for ev in evaluations:
        print(f"::group::{ev.side} evaluation")
        sys.stdout.write(ev.stdout)
        print("::endgroup::")
        if ev.reason.startswith("no_"):
            print(f"event=guardrails_refused reason={ev.reason}")
        exit_code = "none" if ev.exit_code is None else ev.exit_code
        print(f"evaluation={ev.side} sha={ev.sha} outcome={ev.outcome} exit={exit_code} reason={ev.reason or 'none'}")
    passed = combine([(ev.side, ev.outcome) for ev in evaluations])
    print(f"gate=guardrails result={'PASS' if passed else 'FAIL'}")
    if not passed:
        print("::error title=guardrail gate::both the applicable and the candidate evaluation must pass")
    return passed, evaluations


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="git repository holding both commits")
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT, help="seconds per evaluation")
    args = parser.parse_args(argv)
    passed, evaluations = gate(args.repo.resolve(), dict(os.environ), args.timeout)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        try:
            write_summary(summary, evaluations, passed)
        except OSError as exc:
            print(f"event=guardrails_summary_failed detail={type(exc).__name__}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
