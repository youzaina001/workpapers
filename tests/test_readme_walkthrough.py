"""Run the README quickstart shell blocks, in order, in a throwaway copy of this repository.

The test performs the edits the prose asks for between blocks, and checks both stop paths:
the failing-test block fails before the test exists, and the commit block stops without a
commit while the receipt is missing.
"""

import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RECORD = ".agents/tasks/lowercase-label.md"
RECEIPT = ".agents/receipts/lowercase-label/verification.md"


def git_env():
    # Start from a clean slate: no inherited Git state, script inputs, or CDPATH.
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith("GIT_") and k not in ("CHANGE_TYPE", "BASE", "CDPATH")
    }
    env.update(
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_CONFIG_NOSYSTEM="1",
        GIT_AUTHOR_NAME="Workpapers Test",
        GIT_AUTHOR_EMAIL="workpapers-test@example.invalid",
        GIT_COMMITTER_NAME="Workpapers Test",
        GIT_COMMITTER_EMAIL="workpapers-test@example.invalid",
    )
    return env


class ReadmeWalkthroughTests(unittest.TestCase):
    def setUp(self):
        readme = (REPO / "README.md").read_text()
        self.blocks = re.findall(r"```sh\n(.*?)```", readme, re.S)
        self.method = re.findall(r"```python\n(.*?)```", readme, re.S)[0]
        self.assertEqual(len(self.blocks), 4, "the quickstart has four shell blocks")
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name) / "workpapers"
        self.env = git_env()
        tracked = subprocess.run(
            ["git", "-C", str(REPO), "ls-files", "-z"], env=self.env, capture_output=True, check=True
        ).stdout.decode().split("\0")
        for name in filter(None, tracked):
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(REPO / name, target)
        self.git("init", "-q", "-b", "main")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "Baseline")

    def tearDown(self):
        self._tmp.cleanup()

    def git(self, *args):
        return subprocess.run(
            ["git", *args], cwd=self.root, env=self.env, capture_output=True, text=True, check=True
        ).stdout.strip()

    def block(self, number):
        return subprocess.run(
            ["sh", "-c", self.blocks[number - 1]],
            cwd=self.root,
            env=self.env,
            capture_output=True,
            text=True,
            check=False,
        )

    def set_fields(self, **fields):
        path = self.root / RECORD
        text = path.read_text()
        for key, value in fields.items():
            text, count = re.subn(rf"^{key}:.*$", f"{key}: {value}", text, count=1, flags=re.M)
            self.assertEqual(count, 1, key)
        path.write_text(text)

    def check(self):
        return subprocess.run(
            ["bash", "scripts/check-workflow.sh", RECORD],
            cwd=self.root,
            env=self.env,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_quickstart_runs_as_written(self):
        first = self.block(1)
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertIn("PASS: lowercase-label lane=quick phase=frame", first.stdout)

        self.assertNotEqual(self.block(2).returncode, 0, "block 2 must fail before the test exists")
        tests = self.root / "example" / "test_labels.py"
        tests.write_text(tests.read_text().rstrip("\n") + "\n\n" + self.method)
        second = self.block(2)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertIn("FAILED (failures=1)", second.stdout)
        self.set_fields(phase="build", failing_test=".agents/receipts/lowercase-label/failing-test.txt")
        self.assertEqual(self.check().returncode, 0)

        labels = self.root / "example" / "labels.py"
        labels.write_text(labels.read_text().replace("return value.strip()", "return value.strip().lower()"))
        third = self.block(3)
        self.assertEqual(third.returncode, 0, third.stderr)

        self.set_fields(phase="prove")
        receipt = self.root / RECEIPT
        saved = receipt.read_text()
        receipt.unlink()
        before = self.git("rev-parse", "HEAD")
        self.assertNotEqual(self.block(4).returncode, 0, "block 4 must stop without a receipt")
        self.assertEqual(self.git("rev-parse", "HEAD"), before)

        receipt.write_text(saved)
        fourth = self.block(4)
        self.assertEqual(fourth.returncode, 0, fourth.stderr)
        self.assertIn("OK: no plaintext secrets", fourth.stdout)
        self.assertNotEqual(self.git("rev-parse", "HEAD"), before)
        self.assertEqual(self.git("log", "-1", "--format=%s"), "Normalize labels to lowercase")

        self.set_fields(phase="done")
        self.assertEqual(self.check().returncode, 0)
        self.assertEqual(self.git("status", "--porcelain"), "", "records and receipts stay ignored")


if __name__ == "__main__":
    unittest.main()
