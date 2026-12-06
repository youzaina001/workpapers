"""Command-line tests for scripts/new-task.sh and scripts/check-workflow.sh."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
NEW_TASK = REPO / "scripts" / "new-task.sh"
CHECK = REPO / "scripts" / "check-workflow.sh"
# Variables the scripts read, or that change how cd and git behave, are cleared so a
# developer's shell cannot change the result.
CLEARED = ("CHANGE_TYPE", "BASE", "CDPATH")


class WorkflowScriptTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        for kind in ("tasks", "receipts"):
            target = self.root / ".agents" / kind
            target.mkdir(parents=True)
            shutil.copy(REPO / ".agents" / kind / "template.md", target / "template.md")

    def tearDown(self):
        self._tmp.cleanup()

    def run_script(self, script, *args, cwd=None, env=None):
        merged = {k: v for k, v in os.environ.items() if k not in CLEARED and not k.startswith("GIT_")}
        merged.update(env or {})
        return subprocess.run(
            ["bash", str(script), *args],
            cwd=cwd or self.root,
            env=merged,
            capture_output=True,
            text=True,
            check=False,
        )

    def record(self, slug="lowercase-label"):
        return self.root / ".agents" / "tasks" / f"{slug}.md"

    def set_fields(self, slug, **fields):
        path = self.record(slug)
        lines = path.read_text().splitlines()
        for index, line in enumerate(lines):
            key = line.split(":", 1)[0]
            if key in fields:
                lines[index] = f"{key}: {fields[key]}"
        path.write_text("\n".join(lines) + "\n")

    def evidence(self, slug, name):
        path = self.root / ".agents" / "receipts" / slug / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("recorded\n")
        return path.relative_to(self.root).as_posix()

    def test_new_task_renders_the_template(self):
        result = self.run_script(NEW_TASK, "lowercase-label", "quick", env={"BASE": "abc123"})
        self.assertEqual(result.returncode, 0, result.stderr)
        text = self.record().read_text()
        for expected in (
            "task: lowercase-label",
            "lane: quick",
            "phase: frame",
            "change_type: behavior",
            "base: abc123",
            "verification: .agents/receipts/lowercase-label/verification.md",
            "# lowercase-label",
            "## Intent",
            "## Scope",
            "## Done when",
            "## Next action",
        ):
            self.assertIn(expected, text)
        self.assertNotIn("{{", text)
        self.assertTrue((self.root / ".agents" / "receipts" / "lowercase-label").is_dir())

    def test_new_task_keeps_special_characters_in_base(self):
        result = self.run_script(NEW_TASK, "label-base", "quick", env={"BASE": "feat/a&b\\c"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("base: feat/a&b\\c\n", self.record("label-base").read_text())

    def test_new_task_refuses_bad_input_and_existing_records(self):
        self.assertEqual(self.run_script(NEW_TASK, "Bad_Slug", "quick").returncode, 1)
        self.assertEqual(self.run_script(NEW_TASK, "good-slug", "fast").returncode, 1)
        self.assertEqual(self.run_script(NEW_TASK, "good-slug", "quick").returncode, 0)
        again = self.run_script(NEW_TASK, "good-slug", "quick")
        self.assertEqual(again.returncode, 1)
        self.assertIn("already exists", again.stderr)

    def test_new_task_fails_without_a_template(self):
        (self.root / ".agents" / "tasks" / "template.md").unlink()
        result = self.run_script(NEW_TASK, "lowercase-label", "quick")
        self.assertEqual(result.returncode, 1)
        self.assertIn("template", result.stderr)

    def test_frame_passes_and_build_needs_a_failing_test(self):
        self.run_script(NEW_TASK, "lowercase-label", "quick")
        frame = self.run_script(CHECK, ".agents/tasks/lowercase-label.md")
        self.assertEqual(frame.returncode, 0, frame.stderr)
        self.assertIn("PASS: lowercase-label lane=quick phase=frame", frame.stdout)

        self.set_fields("lowercase-label", phase="build")
        build = self.run_script(CHECK, ".agents/tasks/lowercase-label.md")
        self.assertEqual(build.returncode, 1)
        self.assertIn("failing_test (no path recorded)", build.stderr)

    def test_prove_reports_missing_evidence_then_passes(self):
        self.run_script(NEW_TASK, "lowercase-label", "quick")
        failing = self.evidence("lowercase-label", "failing-test.txt")
        self.set_fields("lowercase-label", phase="prove", failing_test=failing)
        missing = self.run_script(CHECK, ".agents/tasks/lowercase-label.md")
        self.assertEqual(missing.returncode, 1)
        self.assertIn("verification -> .agents/receipts/lowercase-label/verification.md (not found)", missing.stderr)

        self.evidence("lowercase-label", "verification.md")
        self.set_fields("lowercase-label", phase="done")
        done = self.run_script(CHECK, ".agents/tasks/lowercase-label.md")
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_standard_lane_done_needs_review(self):
        self.run_script(NEW_TASK, "label-review", "standard")
        failing = self.evidence("label-review", "failing-test.txt")
        self.evidence("label-review", "verification.md")
        self.set_fields("label-review", phase="done", failing_test=failing)
        result = self.run_script(CHECK, ".agents/tasks/label-review.md")
        self.assertEqual(result.returncode, 1)
        self.assertIn("review -> .agents/receipts/label-review/review.md (not found)", result.stderr)

    def test_all_skips_the_template(self):
        self.run_script(NEW_TASK, "lowercase-label", "quick")
        result = self.run_script(CHECK, "--all", ".")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("template", result.stdout + result.stderr)

    def test_evidence_resolves_from_a_subdirectory(self):
        self.run_script(NEW_TASK, "lowercase-label", "quick")
        failing = self.evidence("lowercase-label", "failing-test.txt")
        self.set_fields("lowercase-label", phase="build", failing_test=failing)
        subdir = self.root / "example"
        subdir.mkdir()
        result = self.run_script(CHECK, "../.agents/tasks/lowercase-label.md", cwd=subdir)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_new_task_refuses_option_like_slugs(self):
        for slug in ("--", "-x", "-rf"):
            result = self.run_script(NEW_TASK, slug, "quick")
            self.assertEqual(result.returncode, 1, slug)
            self.assertFalse(self.record(slug).exists(), slug)

    def test_new_task_refuses_a_multiline_base(self):
        result = self.run_script(NEW_TASK, "label-base", "quick", env={"BASE": "main\nphase: done"})
        self.assertEqual(result.returncode, 1)
        self.assertFalse(self.record("label-base").exists())

    def test_new_task_keeps_placeholder_text_in_base(self):
        result = self.run_script(NEW_TASK, "label-base", "quick", env={"BASE": "x{{created}}y"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("base: x{{created}}y\n", self.record("label-base").read_text())

    def test_bare_record_name_resolves_from_the_task_folder(self):
        self.run_script(NEW_TASK, "lowercase-label", "quick")
        failing = self.evidence("lowercase-label", "failing-test.txt")
        self.set_fields("lowercase-label", phase="build", failing_test=failing)
        result = self.run_script(CHECK, "lowercase-label.md", cwd=self.root / ".agents" / "tasks")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_directory_is_not_evidence(self):
        self.run_script(NEW_TASK, "lowercase-label", "quick")
        for value in (".", ".agents/receipts/lowercase-label"):
            self.set_fields("lowercase-label", phase="build", failing_test=value)
            result = self.run_script(CHECK, ".agents/tasks/lowercase-label.md")
            self.assertEqual(result.returncode, 1, value)
            self.assertIn("(not a file)", result.stderr)

    def test_quoted_paths_resolve(self):
        self.run_script(NEW_TASK, "lowercase-label", "quick")
        failing = self.evidence("lowercase-label", "failing-test.txt")
        self.set_fields("lowercase-label", phase="build", failing_test=f'"{failing}"')
        result = self.run_script(CHECK, ".agents/tasks/lowercase-label.md")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_single_quoted_paths_resolve(self):
        self.run_script(NEW_TASK, "lowercase-label", "quick")
        failing = self.evidence("lowercase-label", "failing-test.txt")
        self.set_fields("lowercase-label", phase="build", failing_test=f"'{failing}'")
        result = self.run_script(CHECK, ".agents/tasks/lowercase-label.md")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_cdpath_does_not_change_the_root(self):
        self.run_script(NEW_TASK, "lowercase-label", "quick")
        failing = self.evidence("lowercase-label", "failing-test.txt")
        self.set_fields("lowercase-label", phase="build", failing_test=failing)
        result = self.run_script(CHECK, ".agents/tasks/lowercase-label.md", env={"CDPATH": "."})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("PASS: lowercase-label", result.stdout)

    def test_config_change_needs_a_check(self):
        self.run_script(NEW_TASK, "label-config", "quick", env={"CHANGE_TYPE": "config"})
        self.assertIn("change_type: config", self.record("label-config").read_text())
        self.set_fields("label-config", phase="build")
        missing = self.run_script(CHECK, ".agents/tasks/label-config.md")
        self.assertEqual(missing.returncode, 1)
        self.assertIn("check (no path recorded)", missing.stderr)

    def test_task_must_match_the_file_name(self):
        self.run_script(NEW_TASK, "lowercase-label", "quick")
        self.set_fields("lowercase-label", task="other-name")
        result = self.run_script(CHECK, ".agents/tasks/lowercase-label.md")
        self.assertEqual(result.returncode, 1)
        self.assertIn("task 'other-name' does not match", result.stderr)

    def test_high_risk_done_needs_impact_and_interrogate(self):
        self.run_script(NEW_TASK, "label-risk", "high-risk")
        failing = self.evidence("label-risk", "failing-test.txt")
        for name in ("verification.md", "review.md"):
            self.evidence("label-risk", name)
        self.set_fields("label-risk", phase="done", failing_test=failing)
        result = self.run_script(CHECK, ".agents/tasks/label-risk.md")
        self.assertEqual(result.returncode, 1)
        self.assertIn("impact ->", result.stderr)
        self.assertIn("interrogate ->", result.stderr)
        self.evidence("label-risk", "impact.md")
        self.evidence("label-risk", "interrogate.md")
        self.assertEqual(self.run_script(CHECK, ".agents/tasks/label-risk.md").returncode, 0)

    def test_unattended_needs_a_trail_but_impact_is_optional(self):
        self.run_script(NEW_TASK, "label-run", "unattended")
        failing = self.evidence("label-run", "failing-test.txt")
        for name in ("verification.md", "review.md", "interrogate.md"):
            self.evidence("label-run", name)
        self.set_fields("label-run", phase="interrogate", failing_test=failing)
        interrogate = self.run_script(CHECK, ".agents/tasks/label-run.md")
        self.assertEqual(interrogate.returncode, 0, interrogate.stderr)
        self.set_fields("label-run", phase="done")
        done = self.run_script(CHECK, ".agents/tasks/label-run.md")
        self.assertEqual(done.returncode, 1)
        self.assertIn("trail ->", done.stderr)

    def test_docs_change_needs_a_check(self):
        self.run_script(NEW_TASK, "label-docs", "quick", env={"CHANGE_TYPE": "docs"})
        self.set_fields("label-docs", phase="build")
        missing = self.run_script(CHECK, ".agents/tasks/label-docs.md")
        self.assertEqual(missing.returncode, 1)
        self.assertIn("check (no path recorded)", missing.stderr)
        check = self.evidence("label-docs", "check.txt")
        self.set_fields("label-docs", check=check)
        self.assertEqual(self.run_script(CHECK, ".agents/tasks/label-docs.md").returncode, 0)

    def test_all_with_no_records_fails(self):
        result = self.run_script(CHECK, "--all", ".")
        self.assertEqual(result.returncode, 1)
        self.assertIn("no task records", result.stderr)

    def test_bad_front_matter_fails(self):
        self.run_script(NEW_TASK, "lowercase-label", "quick")
        self.set_fields("lowercase-label", lane="fast")
        result = self.run_script(CHECK, ".agents/tasks/lowercase-label.md")
        self.assertEqual(result.returncode, 1)
        self.assertIn("bad lane 'fast'", result.stderr)


if __name__ == "__main__":
    unittest.main()
