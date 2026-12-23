"""Regression tests for the portable kit. Run with python3 -m unittest discover -s tools."""
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class KitCheckout(unittest.TestCase):
    def test_package_validation_without_local_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(ROOT / "template", root / "template")
            shutil.copytree(ROOT / "skill", root / "skill")
            checker = root / "tools/check_memory.py"
            checker.parent.mkdir()
            shutil.copy(ROOT / "tools/check_memory.py", checker)

            def validate(*args):
                return subprocess.run([sys.executable, str(checker), *args], cwd=root,
                                      capture_output=True, text=True)

            result = validate()
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertFalse((root / "AGENTS.md").exists())
            self.assertFalse((root / ".memory").exists())
            self.assertNotEqual(validate("--project", str(root)).returncode, 0)

            bundled_protocol = root / "skill/open-project-memory/assets/template/.memory/PROTOCOL.md"
            original = bundled_protocol.read_bytes()
            bundled_protocol.write_bytes(original + b"\n")
            result = validate()
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn("bundled starter file .memory/PROTOCOL.md differs", result.stdout)
            bundled_protocol.write_bytes(original)

            agents = root / "AGENTS.md"
            agents.write_text("# Invalid instructions\n")
            result = validate()
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn("AGENTS.md must point to .memory/PROTOCOL.md", result.stdout)
            agents.unlink()

            (root / ".memory").mkdir()
            result = validate()
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn("missing .memory/PROTOCOL.md", result.stdout)


class ProjectMemory(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "target"
        shutil.copytree(ROOT / "template", self.root)
        self.mem = self.root / ".memory"
        self.plan = self.mem / "PLAN.md"
        self.plan.write_text("# Plan: Stage 0 — Setup\n\n## Tasks\n\n- [ ] S0-01 Ship\n")
        self.state = self.mem / "STATE.md"
        self.last = self.journal("zeta", "closed")
        self.state.write_text(f"**Updated:** 2026-12-18\n**Stage:** 0 — Setup\n**Last session:** `journal/{self.last.name}`\n")

    def journal(self, slug, phase, closed="2026-12-18T12:00:00Z"):
        file = self.mem / "journal" / f"2026-12-18-{slug}.md"
        checkpoint = ("Session finished, see Outcome.\n\n**Closed:** " + closed
                      if phase == "closed" else "- **Next action:** Finish release")
        outcome = "" if phase == "active" else "Verified."
        file.write_text(f"# Session\n\n## Resume Point\n\n**Phase:** {phase}\n\n{checkpoint}\n\n"
                        f"## Log\n\n- Worked.\n\n## Outcome\n\n{outcome}\n\n## Open Questions\n\n## Next Steps\n")
        return file

    def check(self, expected=0):
        result = subprocess.run([sys.executable, str(ROOT / "tools/check_memory.py"), "--project", str(self.root)],
                                cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result.stdout

    def test_interruption_found_before_later_sorting_closed_file(self):
        active = self.journal("alpha", "active")
        self.assertIn(active.name, self.check())

    def test_closing_outcome_does_not_hide_unfinished_work(self):
        closing = self.journal("zeta-2", "closing")
        self.assertIn(closing.name, self.check())
        self.state.write_text(self.state.read_text().replace(self.last.name, closing.name))
        self.assertIn(closing.name, self.check())

    def test_legacy_template_comment_is_not_an_outcome(self):
        path = self.journal("legacy", "active")
        path.write_text("## Resume Point\n\nNext action: verify.\n## Outcome\n<!-- fill later -->\n")
        self.assertIn(path.name, self.check())

    def test_overlapping_writers_report_both_files(self):
        names = [self.journal(slug, "active").name for slug in ("one", "two")]
        result = self.check(1)
        for name in names:
            self.assertIn(name, result)

    def test_stale_pointer_even_if_file_exists(self):
        newer = self.journal("alpha", "closed", "2026-12-18T12:02:00Z")
        self.assertIn(newer.name, self.check(1))
        self.state.write_text(self.state.read_text().replace(self.last.name, newer.name))
        self.check()

    def test_last_session_link_checks_the_actual_journal(self):
        path = f"journal/{self.last.name}"
        self.state.write_text(self.state.read_text().replace(f"`{path}`", f"[Setup]({path})"))
        self.check()
        newer = self.journal("newer", "closed", "2026-12-18T12:02:00Z")
        self.assertIn("stale Last session", self.check(1))
        self.state.write_text(self.state.read_text().replace(self.last.name, newer.name))
        self.check()

    def test_migration_log_can_quote_source_links_in_command_output(self):
        report = self.mem / "evidence/2026-12-18-migration.md"
        line = "- [ ] P001-T001 Verify [source](../../../.omo/plans/sync.md)\n"
        for fence in ("```", "~~~~"):
            with self.subTest(fence=fence):
                report.write_text(f"{fence}text\n{line}{fence}\n")
                self.check()
                with report.open("a") as out:
                    out.write(line)
                self.assertIn("broken link", self.check(1))

    def test_pasted_legacy_checklist_cannot_supply_tasks_or_proof(self):
        with self.plan.open("a") as out:
            out.write("\n```markdown\n- [x] S0-01 Ship\n```\n")
        self.check()
        proof = self.mem / "evidence/2026-12-18-migration.md"
        proof.write_text("**Tasks:** S0-01\n\n```text\n## Verdict\n\nDone.\n```\n")
        with (proof.parent / "README.md").open("a") as out:
            out.write(f"| [Import]({proof.name}) | S0-01 | 2026-12-18 |\n")
        self.plan.write_text(f"# Plan: Stage 0 — Setup\n\n## Tasks\n\n"
                             f"- [x] S0-01 Ship [proof](evidence/{proof.name})\n")
        self.assertIn("needs indexed evidence", self.check(1))

    def test_closed_requires_real_outcome(self):
        self.last.write_text(self.last.read_text().replace("Verified.", "<!-- TODO -->"))
        self.assertIn("Outcome", self.check(1))

    def test_incomplete_closed_checkpoint_cannot_hide_active_work(self):
        self.last.write_text(self.last.read_text().replace("**Phase:** closed",
                                                           "**Phase:** closed\n**Phase:** active"))
        self.assertIn(self.last.name, self.check(1))

    def test_installed_project_requires_entry_and_all_templates(self):
        (self.root / "AGENTS.md").write_text("Local conventions\n" * 60)
        (self.mem / "templates" / "session.md").unlink()
        errors = self.check(1)
        self.assertIn("PROTOCOL.md", errors)
        self.assertIn("session.md", errors)

    def detached_installer(self):
        package = self.root.parent / "detached"
        shutil.copytree(ROOT / "skill/open-project-memory", package)
        command = re.search(r"```bash\n(.*?)```", (package / "SKILL.md").read_text(), re.S)[1]

        def install(target):
            env = {"starter": str(package / "assets/template"), "project_root": str(target)}
            return subprocess.run(["bash", "-c", command], env=env, cwd=package,
                                  capture_output=True, text=True)

        return install

    def test_standalone_clean_install_and_retry(self):
        install = self.detached_installer()
        self.root = self.root.parent / "new project"
        self.root.mkdir()
        workflow = self.root / ".github/workflows/test.yml"
        workflow.parent.mkdir(parents=True)
        workflow.write_text("name: Tests\n")
        result = install(self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(workflow.read_text(), "name: Tests\n")
        self.check()
        agents = self.root / "AGENTS.md"
        host = "Host rule\n" * 60 + agents.read_text()
        agents.write_text(host)
        self.assertNotEqual(install(self.root).returncode, 0)
        self.assertEqual(agents.read_text(), host)
        self.check()

    def test_missing_checkpoint_in_closing_is_rejected(self):
        path = self.journal("interrupted", "closing")
        path.write_text(path.read_text().replace("Finish release", "<action>"))
        self.assertIn(path.name, self.check(1))

    def test_done_needs_matching_indexed_proof(self):
        self.plan.write_text(self.plan.read_text().replace("[ ]", "[x]"))
        self.assertIn("S0-01", self.check(1))
        proof = self.mem / "evidence" / "2026-12-18-release.md"
        self.plan.write_text(self.plan.read_text() + f"      [proof](evidence/{proof.name})\n")
        proof.write_text("**Tasks:** S0-01\n\n## Verdict\n\nDone.\n")
        self.assertIn(proof.name, self.check(1))
        (proof.parent / "README.md").write_text(f"| [Test]({proof.name}) | Release | Today |\n")
        self.check()
        proof.write_text("**Tasks:** S0-02\n\n## Verdict\n\nDone.\n")
        self.assertIn("S0-01", self.check(1))

    def test_duplicate_task_and_unexplained_cancellation(self):
        self.plan.write_text(self.plan.read_text() + "- [-] S0-01 Retire\n")
        output = self.check(1)
        self.assertIn("duplicate", output.lower())
        self.assertIn("reason", output.lower())

    def test_new_checked_task_without_id_is_not_skipped(self):
        self.plan.write_text(self.plan.read_text() + "- [x] Deploy\n")
        self.assertIn("Deploy", self.check(1))

    def test_checked_subtask_requires_its_own_proof_link(self):
        proof = self.mem / "evidence" / "2026-12-18-release.md"
        proof.write_text("**Tasks:** S0-01, S0-02\n\n## Verdict\n\nDone.\n")
        (proof.parent / "README.md").write_text(f"| [Test]({proof.name}) | Release | Today |\n")
        link = f"[proof](evidence/{proof.name})"
        parent = self.plan.read_text().replace("[ ]", "[x]")
        child = "  - [x] S0-02 Deploy\n"
        self.plan.write_text(parent + f"      {link}\n" + child)
        self.assertIn("S0-02 needs indexed evidence", self.check(1))
        self.plan.write_text(parent + child + f"        {link}\n")
        self.assertIn("S0-01 needs indexed evidence", self.check(1))
        self.plan.write_text(parent + f"      {link}\n" + child + f"        {link}\n")
        self.check()

    def make_archive(self):
        archive = self.mem / "archive" / "2026-12-18-stage-0.md"
        proof = self.mem / "evidence" / "2026-12-18-check.md"
        proof.write_text("**Tasks:** S0-01\n\n## Verdict\n\nDone.\n")
        (proof.parent / "README.md").write_text(f"| [Test]({proof.name}) | Test | Today |\n")
        (archive.parent / "README.md").write_text(f"| [Stage 0]({archive.name}) | Test | Today |\n")
        self.state.write_text(self.state.read_text().replace("0 — Setup", "1 — Work"))
        self.plan.write_text("# Plan: Stage 1 — Work\n\n## Tasks\n\n- [ ] S1-01 Work\n")
        archive.write_text("# Plan: Stage 0 — Setup\n## Tasks\n- [x] S0-01 Ship "
                           f"[proof](../evidence/{proof.name})\n## Stage results\n"
                           f"- **Evidence:** [closure](../evidence/{proof.name})\n")
        return archive, proof

    def test_archive_rebases_proof_and_rejects_duplicate_transition(self):
        archive, proof = self.make_archive()
        archive.write_text(archive.read_text().replace("[proof](../", "[proof]("))
        self.assertIn(proof.name, self.check(1))
        archive.write_text(archive.read_text().replace("](evidence/", "](../evidence/"))
        self.check()
        shutil.copy(archive, archive.with_name("2026-12-19-stage-0.md"))
        self.assertIn("duplicate", self.check(1).lower())

    def test_duplicate_archive_index_rows(self):
        archive, _ = self.make_archive()
        index = archive.parent / "README.md"
        row = index.read_text()
        alias = f"  | [Again](./{archive.name}#stage-results) | Test | Today |\n"
        for duplicate in (row, alias):
            with self.subTest(duplicate=duplicate):
                index.write_text(row + duplicate)
                error = self.check(1)
                self.assertIn("duplicate archive index row", error)
                self.assertIn(archive.name, error)
        index.write_text(row + f"| Notes | Today | See [results]({archive.name}) |\n")
        self.check()

    def test_closure_proof_must_name_actual_archived_tasks(self):
        archive, proof = self.make_archive()
        closure = proof.with_name("2026-12-18-closure.md")
        index = proof.parent / "README.md"
        index.write_text(index.read_text() + f"| [Closure]({closure.name}) | Stage 0 | Today |\n")
        archive.write_text(archive.read_text().replace(f"[closure](../evidence/{proof.name})",
                                                      f"[closure](../evidence/{closure.name})"))
        for ids in ("S2-01", "S0-99", "S0-01, S0-99"):
            with self.subTest(ids=ids):
                closure.write_text(f"**Tasks:** {ids}\n\n## Verdict\n\nDone.\n")
                error = self.check(1)
                self.assertIn("closure", error)
                self.assertIn(ids.split(", ")[-1], error)
        closure.write_text("**Tasks:** S0-01\n\n## Verdict\n\nDone.\n")
        self.check()

    def test_archived_subtasks_obey_the_same_completion_rules(self):
        archive, proof = self.make_archive()
        before, results = archive.read_text().split("## Stage results")

        def subtask(row):
            archive.write_text(before + "  - [-] S0-02 Skip. Reason: deferred\n"
                               + f"    - {row}\n## Stage results" + results)

        subtask("[ ] S0-03 Pending")
        self.assertIn("invalid status [ ] for S0-03", self.check(1))
        subtask("[x] S0-03 Deploy")
        self.assertIn("S0-03 needs indexed evidence", self.check(1))
        proof.write_text("**Tasks:** S0-01, S0-03\n\n## Verdict\n\nDone.\n")
        subtask(f"[x] S0-03 Deploy [proof](../evidence/{proof.name})")
        self.check()

    def test_detached_installer_refuses_other_agent_instructions(self):
        install = self.detached_installer()
        markers = (
            "AGENTS.override.md", ".codex/config.toml", "CLAUDE.md", ".claude/rules/api.md",
            "opencode.jsonc", ".opencode/commands/build.md", ".pi/APPEND_SYSTEM.md",
            ".omo/plans/storage.md", ".omo/boulder.json", ".sisyphus/plans/auth.md",
            ".cursor/rules/api.mdc", ".cursorrules", "GEMINI.md", ".gemini/settings.json",
            ".github/copilot-instructions.md", ".github/instructions/api.instructions.md",
            "HANDOFF.md", ".memory/journal/2026-12-01-import.md",
        )
        for i, marker in enumerate(markers):
            with self.subTest(marker=marker):
                target = self.root.parent / f"existing project {i}"
                original = target / marker
                original.parent.mkdir(parents=True)
                original.write_text("keep")
                before = set(target.rglob("*"))
                self.assertNotEqual(install(target).returncode, 0)
                self.assertEqual(set(target.rglob("*")), before)
                self.assertEqual(original.read_text(), "keep")

    def test_installer_preserves_dangling_memory_link(self):
        install = self.detached_installer()
        target = self.root.parent / "partial"
        target.mkdir()
        link = target / ".memory"
        link.symlink_to(target / "missing", target_is_directory=True)
        self.assertNotEqual(install(target).returncode, 0)
        self.assertEqual(list(target.iterdir()), [link])
        self.assertTrue(link.is_symlink())
