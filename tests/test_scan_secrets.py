"""Command-line tests for scripts/scan-secrets.py.

Fake credentials are assembled at runtime so this file never holds a literal token.
"""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCAN = REPO / "scripts" / "scan-secrets.py"
FAKE_GITHUB_TOKEN = "gh" + "p_" + "A1b2" * 8
FAKE_VALUE = "local" + "-value-" + "9f8e7d6c5b4a"


class ScanSecretsTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, relative, text):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def scan(self, *extra):
        return subprocess.run(
            [sys.executable, str(SCAN), "--root", str(self.root), *extra],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_clean_tree_passes(self):
        self.write("notes.md", "Nothing to see here.\n")
        result = self.scan()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("OK: no plaintext secrets in 1 file(s).", result.stdout)

    def test_token_is_reported_without_its_value(self):
        self.write("conf.txt", f"github = {FAKE_GITHUB_TOKEN}\n")
        result = self.scan()
        self.assertEqual(result.returncode, 1)
        self.assertIn("conf.txt:1: github-token", result.stdout)
        self.assertNotIn(FAKE_GITHUB_TOKEN, result.stdout + result.stderr)

    def test_tests_directory_is_scanned(self):
        self.write("tests/fixture.txt", f"{FAKE_GITHUB_TOKEN}\n")
        result = self.scan()
        self.assertEqual(result.returncode, 1)
        self.assertIn("tests/fixture.txt:1: github-token", result.stdout)

    def test_placeholders_pass(self):
        self.write("settings.toml", 'api_key = "${SERVICE_API_KEY}"\ntoken = "your-token-here-please"\n')
        result = self.scan()
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_literal_assignment_fails(self):
        name = "pass" + "word"
        self.write("settings.toml", f'{name} = "{FAKE_VALUE}"\n')
        result = self.scan()
        self.assertEqual(result.returncode, 1)
        self.assertIn("settings.toml:1: literal-secret", result.stdout)
        self.assertNotIn(FAKE_VALUE, result.stdout + result.stderr)

    def test_forbidden_value_from_a_local_file(self):
        env_dir = tempfile.TemporaryDirectory()
        self.addCleanup(env_dir.cleanup)
        env_file = Path(env_dir.name) / "values"
        env_file.write_text(f"# local values\nSERVICE_KEY={FAKE_VALUE}\n")
        self.write("notes.md", f"copied {FAKE_VALUE} by mistake\n")
        result = self.scan("--forbid-file", str(env_file))
        self.assertEqual(result.returncode, 1)
        self.assertIn("notes.md:1: forbidden-value:SERVICE_KEY", result.stdout)
        self.assertNotIn(FAKE_VALUE, result.stdout + result.stderr)

    def test_missing_forbid_file_is_an_error(self):
        self.write("notes.md", "clean\n")
        result = self.scan("--forbid-file", str(self.root / "missing-values"))
        self.assertEqual(result.returncode, 2)
        self.assertIn("forbid file not found", result.stderr)

    def test_missing_root_is_an_error(self):
        result = subprocess.run(
            [sys.executable, str(SCAN), "--root", str(self.root / "missing")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("root is not a directory", result.stderr)

    def test_root_inside_a_skipped_folder_is_scanned(self):
        project = self.root / "node_modules" / "project"
        (project).mkdir(parents=True)
        (project / "conf.txt").write_text(f"{FAKE_GITHUB_TOKEN}\n")
        result = subprocess.run(
            [sys.executable, str(SCAN), "--root", str(project)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("conf.txt:1: github-token", result.stdout)

    def test_angle_bracket_inside_a_value_is_not_a_placeholder(self):
        name = "pass" + "word"
        self.write("settings.toml", f'{name} = "Zq8<1xL0pVt93!"\n')
        result = self.scan()
        self.assertEqual(result.returncode, 1, result.stdout)

    def test_angle_bracket_placeholder_passes(self):
        name = "pass" + "word"
        self.write("settings.toml", f'{name} = "<your service password>"\n')
        result = self.scan()
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_more_token_formats(self):
        samples = {
            "aws.txt": ("AS" + "IA" + "ABCDEFGHIJKLMNOP", "aws-access-key"),
            "slack.txt": ("xa" + "pp-1-A1B2C3D4E5-1234567890-" + "ab12" * 8, "slack-token"),
            "ctx.txt": ("ctx7" + "sk-" + "0123abcd-4567-89ef-0123", "context7-key"),
            "enc.txt": ("-----BEGIN ENCRYPTED " + "PRIVATE KEY-----", "private-key"),
            "dsa.txt": ("-----BEGIN DSA " + "PRIVATE KEY-----", "private-key"),
            "pgp.txt": ("-----BEGIN PGP " + "PRIVATE KEY BLOCK-----", "private-key"),
            "bearer.txt": ("authorization: bea" + "rer " + "A1b2C3d4" * 4, "bearer-token"),
            "upper.txt": ("Authorization: Bea" + "rer " + "A1b2C3d4" * 4, "bearer-token"),
            "prefixed.txt": ("TOKEN_" + FAKE_GITHUB_TOKEN, "github-token"),
        }
        for name, (text, _) in samples.items():
            self.write(name, text + "\n")
        result = self.scan()
        self.assertEqual(result.returncode, 1)
        for name, (_, pattern) in samples.items():
            self.assertIn(f"{name}:1: {pattern}", result.stdout)

    def test_ordinary_prose_passes(self):
        self.write(
            "notes.md",
            "Run the xapp-integration-test-suite before release.\n"
            "See bearer authentication-and-authorization-flows in the design notes.\n"
            "The my_config_sk-legacy-settings-loader module reads defaults.\n",
        )
        result = self.scan()
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_forbidden_value_in_a_file_name_is_not_printed(self):
        env_dir = tempfile.TemporaryDirectory()
        self.addCleanup(env_dir.cleanup)
        env_file = Path(env_dir.name) / "values"
        env_file.write_text(f"SERVICE_KEY={FAKE_VALUE}\n")
        self.write(f"notes-{FAKE_VALUE}.txt", f"copied {FAKE_VALUE}\n")
        result = self.scan("--forbid-file", str(env_file))
        self.assertEqual(result.returncode, 1)
        self.assertIn("<redacted path>:1: forbidden-value:SERVICE_KEY", result.stdout)
        self.assertNotIn(FAKE_VALUE, result.stdout + result.stderr)

    def test_token_in_a_file_name_is_not_printed(self):
        self.write(f"{FAKE_GITHUB_TOKEN}.txt", f"{FAKE_GITHUB_TOKEN}\n")
        result = self.scan()
        self.assertEqual(result.returncode, 1)
        self.assertIn("<redacted path>:1: github-token", result.stdout)
        self.assertNotIn(FAKE_GITHUB_TOKEN, result.stdout + result.stderr)

    def test_git_directory_is_skipped(self):
        self.write(".git/config", f"{FAKE_GITHUB_TOKEN}\n")
        self.write("README.md", "clean\n")
        result = self.scan()
        self.assertEqual(result.returncode, 0, result.stdout)


if __name__ == "__main__":
    unittest.main()
