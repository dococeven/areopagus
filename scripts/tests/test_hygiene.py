"""repo-hygiene checks (plan §3.2, §7 step 1): a failing and a passing fixture
for each rule. Fixtures are built in temporary folders; secrets are assembled at
run time so that none is committed."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts import hygiene

ROOT = Path(__file__).resolve().parents[2]
POLICY = hygiene.load_policy(ROOT)
SHA = "3d3c42e5aac5ba805825da76410c181273ba90b1"


class TempTree(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp())

    def tearDown(self) -> None:
        shutil.rmtree(self.root)

    def write(self, rel: str, text: str) -> str:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return rel

    def files(self) -> list[str]:
        return sorted(str(p.relative_to(self.root)) for p in self.root.rglob("*") if p.is_file())


class ActionsAndPublishTest(TempTree):
    def test_actions_unpinned(self) -> None:
        self.write(".github/workflows/a.yml", f"steps:\n  - uses: actions/checkout@{SHA} # v7\n  - uses: ./.github/actions/x\n")
        self.assertEqual(hygiene.check_actions_unpinned(self.root, self.files(), POLICY), [])
        self.write(".github/workflows/b.yml", "steps:\n  - uses: actions/checkout@v7\n")
        self.assertEqual(len(hygiene.check_actions_unpinned(self.root, self.files(), POLICY)), 1)

    def test_actions_unpinned_in_composite_action(self) -> None:
        self.write(".github/actions/x/action.yml", "runs:\n  steps:\n    - uses: actions/setup-python@main\n")
        self.assertEqual(len(hygiene.check_actions_unpinned(self.root, self.files(), POLICY)), 1)

    def test_publish_permission(self) -> None:
        self.write(".github/workflows/a.yml", "permissions:\n  contents: read\n# packages: write is never used\n")
        self.assertEqual(hygiene.check_publish_permission(self.root, self.files(), POLICY), [])
        for text in ("permissions:\n  packages: write\n", "permissions:\n  id-token: write\n", "run: docker push x\n", "run: git push origin HEAD\n"):
            with self.subTest(text=text):
                self.write(".github/workflows/b.yml", text)
                self.assertEqual(len(hygiene.check_publish_permission(self.root, self.files(), POLICY)), 1)

    def test_repository_workflows_pass(self) -> None:
        files = [str(p.relative_to(ROOT)) for p in (ROOT / ".github").rglob("*.yml")]
        self.assertEqual(hygiene.check_actions_unpinned(ROOT, files, POLICY), [])
        self.assertEqual(hygiene.check_publish_permission(ROOT, files, POLICY), [])


class AdrIndexTest(TempTree):
    def setUp(self) -> None:
        super().setUp()
        self.write("documentation/adr/A0001-one.md", "# A0001\n")
        self.write("documentation/adr/A0002-two.md", "# A0002\n")
        self.index("A0001-one.md", "A0002-two.md")

    def index(self, *names: str) -> None:
        rows = "\n".join(f"| [{n[:5]}]({n}) | t | draft |" for n in names)
        self.write("documentation/adr/index.md", f"| ADR | Title | Status |\n|---|---|---|\n{rows}\n")

    def problems(self) -> list[str]:
        return hygiene.check_adr_index(self.root, self.files(), POLICY)

    def test_complete_index_passes(self) -> None:
        self.assertEqual(self.problems(), [])

    def test_addition_not_indexed(self) -> None:
        self.write("documentation/adr/A0003-three.md", "# A0003\n")
        self.assertEqual(self.problems(), ["not in index: A0003-three.md"])

    def test_rename_not_indexed(self) -> None:
        (self.root / "documentation/adr/A0002-two.md").rename(self.root / "documentation/adr/A0002-renamed.md")
        self.assertEqual(len(self.problems()), 2)

    def test_deletion_still_indexed(self) -> None:
        (self.root / "documentation/adr/A0002-two.md").unlink()
        self.assertEqual(self.problems(), ["listed but missing: A0002-two.md"])

    def test_repository_index_passes(self) -> None:
        files = [str(p.relative_to(ROOT)) for p in (ROOT / "documentation/adr").iterdir()]
        self.assertEqual(hygiene.check_adr_index(ROOT, files, POLICY), [])


class PolicyRenderTest(TempTree):
    def test_fresh_render_passes_and_stale_fails(self) -> None:
        self.write(".coderabbit.yaml", "reviews:\n  path_instructions:\n    # BEGIN policy-render\n    # END policy-render\n")
        self.assertEqual(len(hygiene.check_policy_render(self.root, [], POLICY)), 1)
        hygiene.write_policy_render(self.root, POLICY)
        self.assertEqual(hygiene.check_policy_render(self.root, [], POLICY), [])
        stale = dict(POLICY)
        stale["paths"] = {**POLICY["paths"], "code": {**POLICY["paths"]["code"], "prefixes": ["src/"]}}
        self.assertEqual(len(hygiene.check_policy_render(self.root, [], stale)), 1)

    def test_missing_markers_fail(self) -> None:
        self.write(".coderabbit.yaml", "reviews: {}\n")
        self.assertEqual(len(hygiene.check_policy_render(self.root, [], POLICY)), 1)

    def test_repository_render_is_current(self) -> None:
        self.assertEqual(hygiene.check_policy_render(ROOT, [], POLICY), [])


class PrivateFilesTest(unittest.TestCase):
    def test_private_files(self) -> None:
        # T14 (A2): every .env.* is private, the example file is env.example.
        bad = ["local/bundle/panel.yaml", "deploy/clients.yaml", "x/clients-prod.yml", ".env", "config/.env.prod",
               ".env.example", ".env.local", "data/areopagus.sqlite", "areopagus.db", "a.sqlite-wal"]
        good = ["env.example", "documentation/local-files.md", "src/areopagus/clients.py", "localdir/x", "README.md"]
        self.assertEqual(hygiene.check_private_files(ROOT, bad, POLICY), bad)
        self.assertEqual(hygiene.check_private_files(ROOT, good, POLICY), [])


class CodeWithoutPyprojectTest(TempTree):
    def test_src_without_pyproject(self) -> None:
        self.assertEqual(hygiene.check_code_without_pyproject(self.root, ["README.md"], POLICY), [])
        self.assertEqual(len(hygiene.check_code_without_pyproject(self.root, ["src/areopagus/x.py"], POLICY)), 1)
        self.write("pyproject.toml", "[project]\nname = 'x'\n")
        self.assertEqual(hygiene.check_code_without_pyproject(self.root, ["src/areopagus/x.py"], POLICY), [])


def _runs(*command: str) -> bool:
    try:
        return subprocess.run(command, capture_output=True).returncode == 0
    except OSError:
        return False


@unittest.skipUnless(_runs("detect-secrets", "--version") and shutil.which("detect-secrets-hook"), "detect-secrets not installed")
class SecretsScanTest(TempTree):
    def baseline(self) -> None:
        out = subprocess.run(["detect-secrets", "scan"], cwd=self.root, capture_output=True, text=True, check=True).stdout
        (self.root / ".secrets.baseline").write_text(out, encoding="utf-8")

    def test_clean_tree_passes_and_new_secret_fails(self) -> None:
        self.write("README.md", "Nothing secret here.\n")
        self.baseline()
        self.assertEqual(hygiene.check_secrets_scan(self.root, self.files(), POLICY), [])
        fake_key = "AKIA" + "Q" * 4 + "R" * 4 + "S" * 4 + "T" * 4  # synthetic, assembled at run time
        self.write("config.txt", f"aws_access_key_id = {fake_key}\n")
        self.assertEqual(len(hygiene.check_secrets_scan(self.root, self.files(), POLICY)), 1)


if __name__ == "__main__":
    unittest.main()
