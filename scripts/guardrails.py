#!/usr/bin/env python3
"""PR guardrails G1-G6 for the Areopagus repository.

Reads the policy (``.github/guardrails/policy.toml``), the pull request's title,
body and labels, and the paths it changes, then prints one result per rule.
Exits 1 if any rule fails. Standard library only.

Inputs (environment, set by ``.github/workflows/pr-workflow-guardrails.yml``):
``PR_TITLE``, ``PR_BODY``, ``PR_LABELS`` (JSON list of names), ``BASE_SHA``,
``HEAD_SHA``. ``HEAD_SHA`` is the PR head commit, never the synthetic merge
commit.
"""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import os
import re
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any, Iterable, Protocol

ROOT = Path(__file__).resolve().parent.parent
POLICY_PATH = ROOT / ".github" / "guardrails" / "policy.toml"
POLICY_REPO_PATH = ".github/guardrails/policy.toml"

Policy = dict[str, Any]


# ---------------------------------------------------------------------------
# Policy and path categories
# ---------------------------------------------------------------------------


def load_policy(path: Path = POLICY_PATH) -> Policy:
    with path.open("rb") as handle:
        return tomllib.load(handle)


def category_regex(policy: Policy, name: str) -> re.Pattern[str]:
    """Compile the regular expression of a path category."""
    paths = policy["paths"]
    category = paths[name]
    parts = [re.escape(prefix) for prefix in category.get("prefixes", [])]
    parts += [re.escape(file) + "$" for file in category.get("files", [])]
    alternatives = ["^(?:" + "|".join(parts) + ")"] if parts else []
    if category.get("containers", False):
        alternatives += list(paths["container_patterns"])
    if not alternatives:
        return re.compile(r"(?!)")
    return re.compile("|".join(f"(?:{alt})" for alt in alternatives))


def in_category(policy: Policy, name: str, path: str) -> bool:
    return category_regex(policy, name).search(path) is not None


# ---------------------------------------------------------------------------
# Pull request and repository access
# ---------------------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class Change:
    status: str  # A, M, D, R, C, T
    path: str
    old_path: str | None = None

    def paths(self) -> list[str]:
        return [p for p in (self.old_path, self.path) if p]


@dataclasses.dataclass(frozen=True)
class PullRequest:
    title: str
    body: str
    labels: tuple[str, ...]
    base_sha: str
    head_sha: str


class Repo(Protocol):
    def show(self, rev: str, path: str) -> str | None: ...

    def is_ancestor(self, ancestor: str, descendant: str) -> bool: ...

    def changed_files(self, old: str, new: str) -> list[str]: ...

    def merges(self, old: str, new: str) -> list[str]: ...

    def changes(self, base: str, head: str) -> list[Change]: ...


class GitRepo:
    """Repository access through the ``git`` command line."""

    def __init__(self, cwd: Path) -> None:
        self.cwd = cwd

    def _git(self, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", *args],
            cwd=self.cwd,
            capture_output=True,
            text=True,
            check=check,
        )

    def show(self, rev: str, path: str) -> str | None:
        result = self._git("show", f"{rev}:{path}", check=False)
        return result.stdout if result.returncode == 0 else None

    def is_ancestor(self, ancestor: str, descendant: str) -> bool:
        result = self._git("merge-base", "--is-ancestor", ancestor, descendant, check=False)
        return result.returncode == 0

    def changed_files(self, old: str, new: str) -> list[str]:
        out = self._git("diff", "--name-only", "--no-renames", "-z", old, new).stdout
        return [p for p in out.split("\0") if p]

    def merges(self, old: str, new: str) -> list[str]:
        out = self._git("rev-list", "--merges", f"{old}..{new}").stdout
        return out.split()

    def changes(self, base: str, head: str) -> list[Change]:
        out = self._git("diff", "--name-status", "-M", "-z", f"{base}...{head}").stdout
        tokens = [t for t in out.split("\0") if t != ""]
        changes: list[Change] = []
        i = 0
        while i < len(tokens):
            status = tokens[i][0]
            if status in ("R", "C"):
                changes.append(Change(status, tokens[i + 2], tokens[i + 1]))
                i += 3
            else:
                changes.append(Change(status, tokens[i + 1]))
                i += 2
        return changes


# ---------------------------------------------------------------------------
# Results
# ---------------------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class Result:
    rule: str
    ok: bool
    detail: str


def changed_paths(changes: Iterable[Change]) -> list[str]:
    seen: list[str] = []
    for change in changes:
        for path in change.paths():
            if path not in seen:
                seen.append(path)
    return seen


# ---------------------------------------------------------------------------
# Title, body and dossier parsing
# ---------------------------------------------------------------------------


def title_regex(policy: Policy) -> re.Pattern[str]:
    types = "|".join(re.escape(t) for t in policy["identifiers"]["pr_types"])
    return re.compile(rf"^(?P<type>{types})(?:\((?P<scope>[^()\s]+)\))?!?: \S.*$")


def story_regex(policy: Policy) -> re.Pattern[str]:
    return re.compile("^" + policy["identifiers"]["story_id"] + "$")


def title_story(policy: Policy, title: str) -> str | None:
    match = title_regex(policy).match(title.strip())
    if not match or not match.group("scope"):
        return None
    scope = match.group("scope")
    return scope if story_regex(policy).match(scope) else None


def body_field(body: str, name: str) -> str | None:
    match = re.search(rf"^{re.escape(name)}:[ \t]*(\S+)[ \t]*$", body, re.MULTILINE)
    return match.group(1) if match else None


def pr_story(policy: Policy, pr: PullRequest) -> str | None:
    """The PR's Story id: from the title, else from the body's `Story:` line."""
    story = title_story(policy, pr.title)
    if story:
        return story
    candidate = body_field(pr.body, "Story")
    if candidate and story_regex(policy).match(candidate):
        return candidate
    return None


def is_exempt(policy: Policy, pr: PullRequest) -> bool:
    labels = {label.strip().lower() for label in pr.labels}
    return bool(labels & {label.lower() for label in policy["rules"]["exemption_labels"]})


def split_dossier(policy: Policy, text: str) -> tuple[str, str | None]:
    """Split a dossier into (text above the verdict heading, verdict block).

    The verdict block starts at the last line that is exactly the heading.
    """
    heading = policy["dossier"]["verdict_heading"]
    matches = list(re.finditer(rf"^{re.escape(heading)}[ \t]*$", text, re.MULTILINE))
    if not matches:
        return text, None
    start = matches[-1].start()
    return text[:start], text[start:]


def dossier_digest(policy: Policy, text: str) -> str:
    above, _ = split_dossier(policy, text)
    return hashlib.sha256(above.encode("utf-8")).hexdigest()


@dataclasses.dataclass(frozen=True)
class VerdictInfo:
    story: str | None
    verdict: str | None
    waiver_complete: bool


def parse_dossier(policy: Policy, text: str) -> VerdictInfo:
    cfg = policy["dossier"]
    above, block = split_dossier(policy, text)
    story_match = re.search(cfg["story_line"], above, re.MULTILINE)
    verdict = None
    waiver = False
    if block is not None:
        verdict_match = re.search(cfg["verdict_line"], block, re.MULTILINE)
        verdict = verdict_match.group("verdict") if verdict_match else None
        waiver = re.search(cfg["waiver_line"], block, re.MULTILINE) is not None
    return VerdictInfo(story_match.group("id") if story_match else None, verdict, waiver)


def verdict_accepted(info: VerdictInfo) -> tuple[bool, str]:
    if info.verdict == "PASSED":
        return True, "verdict PASSED"
    if info.verdict in ("REJECTED", "INCONCLUSIVE"):
        if info.waiver_complete:
            return True, f"verdict {info.verdict} with a complete waiver"
        return False, f"verdict {info.verdict} without a complete waiver"
    return False, "no verdict line in the verdict block"


def dependencies_section(body: str, name: str) -> str | None:
    match = re.search(rf"^## {re.escape(name)}[ \t]*$", body, re.MULTILINE)
    if not match:
        return None
    rest = body[match.end() :]
    following = re.search(r"^## ", rest, re.MULTILINE)
    section = rest[: following.start()] if following else rest
    section = re.sub(r"<!--.*?-->", "", section, flags=re.DOTALL)
    return section.strip()


# ---------------------------------------------------------------------------
# Evidence block (G5)
# ---------------------------------------------------------------------------

FENCE = re.compile(r"^```ya?ml[ \t]*\n(.*?)^```[ \t]*$", re.MULTILINE | re.DOTALL)


def parse_evidence(policy: Policy, body: str) -> tuple[dict[str, str] | None, list[str]]:
    """Extract the evidence block. Returns (fields, errors)."""
    root = policy["evidence"]["root_key"]
    blocks = []
    for match in FENCE.finditer(body):
        lines = [line for line in match.group(1).splitlines() if line.strip()]
        if lines and lines[0].strip() == f"{root}:":
            blocks.append(lines[1:])
    if not blocks:
        return None, ["evidence block missing"]
    if len(blocks) > 1:
        return None, ["more than one evidence block"]
    fields: dict[str, str] = {}
    errors: list[str] = []
    line_re = re.compile(r"^[ \t]+([A-Za-z_][A-Za-z0-9_]*):[ \t]*(.*?)[ \t]*$")
    for line in blocks[0]:
        match = line_re.match(line)
        if not match:
            errors.append(f"malformed evidence line: {line.strip()[:60]}")
            continue
        key, raw = match.group(1), match.group(2)
        value = _yaml_scalar(raw)
        if key in fields:
            errors.append(f"duplicate evidence field: {key}")
        fields[key] = value
    expected = policy["evidence"]["fields"]
    for key in fields:
        if key not in expected:
            errors.append(f"unknown evidence field: {key}")
    for key, pattern in expected.items():
        if key not in fields:
            errors.append(f"missing evidence field: {key}")
        elif not re.match(pattern, fields[key]):
            errors.append(f"malformed evidence field: {key}")
    return fields, errors


def _yaml_scalar(raw: str) -> str:
    raw = raw.strip()
    for quote in ('"', "'"):
        if raw.startswith(quote):
            end = raw.find(quote, 1)
            return raw[1:end] if end > 0 else raw[1:]
    return re.sub(r"\s+#.*$", "", raw).strip()


def check_evidence(policy: Policy, pr: PullRequest, repo: Repo, story: str | None) -> list[str]:
    fields, errors = parse_evidence(policy, pr.body)
    if fields is None or errors:
        return errors
    if story is None or fields["story_id"] != story:
        errors.append("evidence story_id differs from the PR's Story")
    base, head = fields["reviewed_base_sha"], fields["reviewed_head_sha"]
    if not repo.is_ancestor(head, pr.head_sha):
        errors.append("reviewed_head_sha is not an ancestor of the PR head (rebased or unknown)")
        return errors
    if not repo.is_ancestor(base, head):
        errors.append("reviewed_base_sha is not an ancestor of reviewed_head_sha")
    if repo.merges(head, pr.head_sha):
        errors.append("merge commit after the reviewed commit: review again")
    dossier = fields["dossier"]
    later = [p for p in repo.changed_files(head, pr.head_sha) if p != dossier]
    if later:
        errors.append("changes after the reviewed commit: " + ", ".join(sorted(later)[:10]))
    text = repo.show(pr.head_sha, dossier)
    if text is None:
        errors.append(f"evidence dossier not found: {dossier}")
        return errors
    reviewed = repo.show(head, dossier)
    if reviewed is None:
        errors.append("evidence dossier did not exist at the reviewed commit")
    elif split_dossier(policy, reviewed)[0] != split_dossier(policy, text)[0]:
        errors.append("evidence dossier changed above its verdict heading after the review")
    if dossier_digest(policy, text) != fields["dossier_sha256"]:
        errors.append("dossier_sha256 does not match the dossier text above its verdict heading")
    info = parse_dossier(policy, text)
    if info.verdict is not None and info.verdict != fields["verdict"]:
        errors.append("evidence verdict differs from the dossier's verdict line")
    if fields["verdict"] != "PASSED" and not info.waiver_complete:
        errors.append(f"evidence verdict {fields['verdict']} without a complete waiver in the dossier")
    return errors


# ---------------------------------------------------------------------------
# Rules
# ---------------------------------------------------------------------------


def rule_g1(policy: Policy, pr: PullRequest) -> Result:
    if is_exempt(policy, pr):
        ok = title_regex(policy).match(pr.title.strip()) is not None
        return Result("G1", ok, "exempt label: conventional title" + ("" if ok else " missing"))
    if title_story(policy, pr.title):
        return Result("G1", True, "title carries a Story id")
    return Result("G1", False, "title is not `type(STORY-ID): summary`")


def rule_g2(policy: Policy, pr: PullRequest) -> Result:
    if is_exempt(policy, pr):
        return Result("G2", True, "exempt label")
    # The title itself is G1's concern; G2 compares with it when it carries an id.
    story = title_story(policy, pr.title)
    body_story = body_field(pr.body, "Story")
    if body_story is None or not story_regex(policy).match(body_story):
        return Result("G2", False, "body has no valid `Story: <id>` line")
    if story is not None and body_story != story:
        return Result("G2", False, "body `Story:` id differs from the title's id")
    if not re.search(r"\b(Closes|Refs) #[0-9]+\b", pr.body):
        return Result("G2", False, "body has no `Closes #<n>` or `Refs #<n>`")
    return Result("G2", True, "Story and issue reference present")


def rule_g3(policy: Policy, pr: PullRequest, repo: Repo, paths: list[str]) -> Result:
    code = [p for p in paths if in_category(policy, "code", p)]
    if not code:
        return Result("G3", True, "no code path changed")
    cfg = policy["rules"]["G3"]
    dossier = body_field(pr.body, cfg["body_field"])
    if not dossier or not dossier.startswith(cfg["dossier_dir"]) or not dossier.endswith(".md"):
        return Result("G3", False, f"code paths changed; no `{cfg['body_field']}: {cfg['dossier_dir']}<file>.md` line")
    text = repo.show(pr.head_sha, dossier)
    if text is None:
        return Result("G3", False, f"plan dossier not found: {dossier}")
    story = pr_story(policy, pr)
    info = parse_dossier(policy, text)
    if story is None or info.story != story:
        return Result("G3", False, "plan dossier Story id differs from the PR's")
    ok, detail = verdict_accepted(info)
    if not ok:
        return Result("G3", False, f"plan dossier: {detail}")
    base_text = repo.show(pr.base_sha, dossier)
    if base_text is not None and base_text == text:
        return Result("G3", True, f"plan dossier on the base branch, {detail}")
    fields, errors = parse_evidence(policy, pr.body)
    if fields is None or errors:
        return Result("G3", False, "plan dossier changed by this PR and no valid evidence block binds it")
    reviewed_head = fields["reviewed_head_sha"]
    if not repo.is_ancestor(reviewed_head, pr.head_sha):
        return Result("G3", False, "reviewed_head_sha is not an ancestor of the PR head")
    reviewed = repo.show(reviewed_head, dossier)
    if reviewed is None or split_dossier(policy, reviewed)[0] != split_dossier(policy, text)[0]:
        return Result("G3", False, "plan dossier changed above its verdict heading after the reviewed commit")
    return Result("G3", True, f"plan dossier bound to the reviewed commit, {detail}")


def _dependency_lists(policy_text: str | None) -> tuple[frozenset[str], frozenset[str]]:
    if policy_text is None:
        return frozenset(), frozenset()
    deps = tomllib.loads(policy_text).get("dependencies", {})
    return frozenset(deps.get("allowed_runtime", [])), frozenset(deps.get("allowed_development", []))


def rule_g4(policy: Policy, pr: PullRequest, repo: Repo, paths: list[str]) -> Result:
    cfg = policy["rules"]["G4"]
    adr = re.compile(cfg["adr_pattern"])
    adr_changed = [p for p in paths if adr.match(p)]
    problems: list[str] = []
    if adr_changed:
        missing = [c for c in cfg["adr_companions"] if c not in paths]
        if missing:
            problems.append("ADR changed without " + ", ".join(missing))
    before = _dependency_lists(repo.show(pr.base_sha, POLICY_REPO_PATH))
    after = _dependency_lists(repo.show(pr.head_sha, POLICY_REPO_PATH))
    if before != after and not adr_changed:
        problems.append("allowed dependencies changed without an ADR change")
    if problems:
        return Result("G4", False, "; ".join(problems))
    return Result("G4", True, "ADR index, context and dependency lists consistent")


def rule_g5(policy: Policy, pr: PullRequest, repo: Repo, paths: list[str]) -> Result:
    sensitive = [p for p in paths if in_category(policy, "sensitive", p)]
    if not sensitive:
        return Result("G5", True, "no sensitive path changed")
    errors = check_evidence(policy, pr, repo, pr_story(policy, pr))
    if errors:
        return Result("G5", False, "sensitive paths changed; " + "; ".join(errors))
    return Result("G5", True, "valid evidence block")


def rule_g6(policy: Policy, pr: PullRequest, paths: list[str]) -> Result:
    cfg = policy["rules"]["G6"]
    if not any(p in cfg["files"] for p in paths):
        return Result("G6", True, "no dependency file changed")
    section = dependencies_section(pr.body, cfg["section"])
    if not section:
        return Result("G6", False, f"dependency files changed; `## {cfg['section']}` section missing or empty")
    return Result("G6", True, f"`## {cfg['section']}` section present")


def visible_body(body: str) -> str:
    """The PR body without HTML comments (template guidance is never evidence)."""
    return re.sub(r"<!--.*?(-->|$)", "", body, flags=re.DOTALL)


def evaluate(policy: Policy, pr: PullRequest, repo: Repo) -> list[Result]:
    pr = dataclasses.replace(pr, body=visible_body(pr.body))
    paths = changed_paths(repo.changes(pr.base_sha, pr.head_sha))
    return [
        rule_g1(policy, pr),
        rule_g2(policy, pr),
        rule_g3(policy, pr, repo, paths),
        rule_g4(policy, pr, repo, paths),
        rule_g5(policy, pr, repo, paths),
        rule_g6(policy, pr, paths),
    ]


# ---------------------------------------------------------------------------
# Command line
# ---------------------------------------------------------------------------


def _report(results: list[Result]) -> int:
    failed = False
    for result in results:
        status = "pass" if result.ok else "fail"
        print(f"guardrail={result.rule} result={status} detail={json.dumps(result.detail)}")
        if not result.ok:
            failed = True
            print(f"::error title=guardrail {result.rule}::{result.detail}")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as handle:
            handle.write("| Rule | Result | Detail |\n|---|---|---|\n")
            for result in results:
                handle.write(f"| {result.rule} | {'pass' if result.ok else '**fail**'} | {result.detail} |\n")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--policy", type=Path, default=POLICY_PATH, help="policy file to evaluate with")
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="git working tree")
    parser.add_argument("--digest", type=Path, metavar="DOSSIER", help="print the dossier_sha256 of a dossier and exit")
    args = parser.parse_args(argv)
    if args.digest:
        print(dossier_digest(load_policy(args.policy), args.digest.read_text(encoding="utf-8")))
        return 0
    try:
        labels = tuple(json.loads(os.environ.get("PR_LABELS") or "[]"))
        pr = PullRequest(
            title=os.environ["PR_TITLE"],
            body=os.environ.get("PR_BODY") or "",
            labels=labels,
            base_sha=os.environ["BASE_SHA"],
            head_sha=os.environ["HEAD_SHA"],
        )
    except (KeyError, ValueError) as exc:
        print(f"event=guardrails_refused reason=missing_input detail={type(exc).__name__}")
        return 2
    return _report(evaluate(load_policy(args.policy), pr, GitRepo(args.repo)))


if __name__ == "__main__":
    sys.exit(main())
