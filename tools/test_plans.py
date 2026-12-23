"""Exercise the public checker on isolated Markdown projects."""
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def tasks(scope, rows):
    (scope / "TODO.md").write_text("# TODO\n\n## Tasks\n\n" + rows + "\n")


def journal(scope, phase="active", slug="work"):
    path = scope / "journal" / f"2026-12-23-{slug}.md"
    point = "- **Next action:** Retest parser"
    outcome = ""
    if phase == "closed":
        point = "**Closed:** 2026-12-23T12:00:00Z\nSession finished, see Outcome."
        outcome = "Saved work."
    path.write_text(f"## Resume Point\n\n**Phase:** {phase}\n{point}\n\n## Outcome\n\n{outcome}\n")
    return path


def proof(scope, task):
    path = scope / "evidence/2026-12-23-test.md"
    path.write_text(f"**Tasks:** {task}\n\n## Verdict\n\nDone. Tests passed.\n")
    with (scope / "evidence/README.md").open("a") as out:
        out.write(f"| [Tests]({path.name}) | {task} | 2026-12-23 |\n")
    return f"[checks](evidence/{path.name})"


class Plans(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "new project"
        shutil.copytree(ROOT / "template", self.root)
        self.mem = self.root / ".memory"
        self.index = self.mem / "plans/README.md"
        self.index.parent.mkdir(exist_ok=True)
        self.index.write_text("# Plans\n\n| Plan | Topic |\n|---|---|\n")
        tasks(self.mem, "- [ ] T001 Check docs")

    def check(self, *args, error=None):
        result = subprocess.run([sys.executable, "-B", str(ROOT / "tools/check_memory.py"),
                                 "--project", str(self.root), *args],
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 1 if error else 0, result.stdout + result.stderr)
        if error:
            self.assertIn(error, result.stdout)
        return result.stdout

    def plan(self, key="P001", slug="auth", status="active", owner="-", rows="- [ ] T002 Login"):
        folder = self.index.parent / f"{key}-{slug}"
        folder.mkdir()
        (folder / "journal").mkdir()
        (folder / "evidence").mkdir()
        (folder / "evidence/README.md").write_text("| Evidence | Tasks | Date |\n|---|---|---|\n")
        (folder / "PLAN.md").write_text(
            f"# Plan: {key} — {slug}\n\n**Status:** {status}\n**Owner:** {owner}\n"
            "**Goal:** Ship\n**Definition of done:** Tests pass\n")
        (folder / "STATE.md").write_text(
            f"**Plan:** {key}\n**Last session:** _none yet_\n**Next action:** Retest parser\n")
        tasks(folder, rows)
        with self.index.open("a") as out:
            out.write(f"| [{key}]({folder.name}/PLAN.md) | {slug} |\n")
        return folder

    def test_duplicates_missing_and_unindexed_plans_are_not_silently_skipped(self):
        first = self.plan()
        original = self.index.read_text()
        self.index.write_text(original.split("| [P001]")[0])
        self.check(error="P001")
        self.index.write_text(original + original.splitlines()[-1] + "\n")
        self.check(error="P001")
        self.index.write_text(original)
        self.plan("P001", "other", rows="- [ ] T003 Deploy")
        self.check(error="duplicate plan")
        (first / "STATE.md").unlink()
        self.check(error="STATE.md")

    def test_wrong_registry_id_cannot_redirect_a_writer(self):
        self.plan()
        self.index.write_text(self.index.read_text().replace("[P001]", "[P002]"))
        self.check(error="P002")

    def test_invalid_plan_lifecycle_and_open_terminal_tasks(self):
        folder = self.plan()
        path = folder / "PLAN.md"
        original = path.read_text()
        for status in ("unknown", "completed", "cancelled", "archived", "blocked"):
            with self.subTest(status=status):
                path.write_text(original.replace("active", status))
                self.check(error="P001")
        path.write_text(original.replace("active", "completed"))
        tasks(folder, "- [x] T002 Login " + proof(folder, "T002"))
        self.check()
        path.write_text(original.replace("active", "archived"))
        self.check()

    def test_pause_resume_and_interrupted_close_are_distinct(self):
        folder = self.plan(owner="agent@auth")
        point = journal(folder)
        self.assertIn("P001-auth/journal/" + point.name, self.check())
        self.plan("P002", "api", rows="- [ ] T003 API")
        state = folder / "STATE.md"
        state.write_text(state.read_text().replace("_none yet_", f"journal/{point.name}"))
        journal(folder, "closing")
        plan = folder / "PLAN.md"
        active = plan.read_text()
        plan.write_text(active.replace("active", "paused").replace("agent@auth", "-"))
        self.assertIn("Review closing session", self.check())
        journal(folder, "closed")
        self.assertNotIn("Review ", self.check())
        saved = state.read_text()
        state.write_text(saved.replace("Retest parser", "<action>"))
        self.check(error="Next action")
        state.write_text(saved)
        plan.write_text(active.replace("agent@auth", "next@auth"))
        other = journal(folder, slug="resume")
        self.assertIn(other.name, self.check())
        state.write_text(saved.replace(point.name, "wrong.md"))
        self.check(error="Last session")

    def test_two_writers_in_one_tree_require_reconciliation(self):
        auth = self.plan(owner="first@auth")
        api = self.plan("P002", "api", owner="second@api", rows="- [ ] P002-T001 API")
        self.check()
        journal(auth)
        journal(api)
        output = self.check(error="multiple unfinished sessions")
        self.assertIn("P001-auth/journal", output)
        self.assertIn("P002-api/journal", output)

    def test_plan_writer_needs_one_owner(self):
        folder = self.plan()
        journal(folder)
        self.check(error="Owner")
        with (folder / "PLAN.md").open("a") as out:
            out.write("**Owner:** other@main\n")
        self.check(error="Owner")

    def test_legacy_projects_and_simple_stage_pause(self):
        shutil.rmtree(self.index.parent)
        (self.mem / "TODO.md").unlink()
        self.check()
        p = self.mem / "PLAN.md"
        p.write_text(p.read_text().replace("**Started:**", "**Status:** paused\n**Started:**"))
        self.check(error="Next action")
        with (self.mem / "STATE.md").open("a") as out:
            out.write("\n**Next action:** Finish setup\n")
        self.assertIn("paused", self.check("--summary", "--plan", "stage"))

    def test_moving_a_task_preserves_its_id_and_does_not_duplicate_progress(self):
        folder = self.plan(rows="- [ ] T001 Check docs")
        self.check(error="duplicate task T001")
        tasks(self.mem, "")
        self.check()
        second = self.plan("P002", "api", rows="- [ ] T003 API\n  Depends: T001")
        tasks(folder, "")
        tasks(second, "- [ ] T003 API\n  Depends: T001\n- [ ] T001 Check docs")
        summary = self.check("--summary")
        self.assertEqual(summary.count("Check docs"), 1)
        self.assertIn("Check docs", self.check("--summary", "--plan", "P002"))
        self.assertNotIn("Check docs", self.check("--summary", "--plan", "P001"))

    def test_checked_tasks_need_proof_in_their_own_scope(self):
        folder = self.plan()
        for scope in (self.mem, folder):
            key = "T001" if scope == self.mem else "T002"
            tasks(scope, f"- [x] {key} Tests")
            self.check(error=key)
            tasks(scope, f"- [x] {key} Tests " + proof(scope, key))
            self.check()
        tasks(folder, "- [x] T002 Tests [foreign](../../evidence/2026-12-23-test.md)")
        proof(self.mem, "T001, T002")
        self.check(error="T002")

    def test_malformed_tasks_cannot_disappear(self):
        for rows in ("- [ ] Unknown", "- [ ] T005", "- [?] T005 Ship", "- [!] T005 Ship",
                     "- [-] T005 Ship", "- [ ] T005 Ship\n  Priority: urgent",
                     "- [ ] T005 Ship\n  Depends: ", "- [ ] T005 Ship\n  - [x] T006 Deploy"):
            with self.subTest(rows=rows):
                tasks(self.mem, rows)
                self.check(error="TODO.md")

    def test_cross_plan_cycles_and_unknown_dependencies(self):
        folder = self.plan(rows="- [ ] T002 Login\n  Depends: T003")
        self.check(error="T003")
        self.plan("P002", "api", rows="- [ ] T003 API\n  Depends: T001")
        tasks(self.mem, "- [ ] T001 Check docs\n  Depends: T002")
        self.check(error="cycle")
        tasks(folder, "- [ ] T002 Login\n  Depends: T002")
        self.check(error="cycle")

    def test_unmet_dependency_blocks_start_and_completion(self):
        folder = self.plan(rows="- [~] T002 Login\n  Depends: T001")
        self.check(error="T001")
        tasks(folder, "- [x] T002 Login " + proof(folder, "T002") + "\n  Depends: T001")
        self.check(error="T001")
        tasks(self.mem, "- [x] T001 Docs " + proof(self.mem, "T001"))
        self.check()

    def test_read_only_overview_combines_scopes_and_filters_by_effective_status(self):
        first = self.plan(rows="- [ ] T002 Login\n  Priority: high\n  Depends: T001\n"
                               "- [~] T003 Forms\n- [!] T004 Build\n  Reason: waiting for CI")
        self.plan("P002", "api", status="paused", rows="- [~] P002-T001 Endpoints")
        with (self.mem / "TODO.md").open("a") as out:
            out.write("- [x] T005 Release " + proof(self.mem, "T005") + "\n")

        def snapshot():
            return {p: p.read_bytes() for p in self.mem.rglob("*") if p.is_file()}

        before = snapshot()
        summary = self.check("--summary")
        for value in ("T001", "S0-01", "P001", "P002", "1/2", "0/3", "high", "Release", "Endpoints"):
            self.assertIn(value, summary)
        blocked = self.check("--summary", "--status", "blocked")
        self.assertIn("Login", blocked)
        self.assertIn("T001", blocked)
        self.assertIn("waiting for CI", blocked)
        self.assertNotIn("Forms", blocked)
        self.assertNotIn("Endpoints", blocked)
        self.assertIn("Endpoints", self.check("--summary", "--status", "paused"))
        active = self.check("--summary", "--status", "active")
        self.assertIn("Forms", active)
        self.assertNotIn("Endpoints", active)
        self.assertIn("Check docs", self.check("--summary", "--plan", "global", "--status", "ready"))
        self.assertEqual(before, snapshot())
        self.check("--summary", "--plan", "P099", error="P099")
        tasks(first, "- [ ] T002 Login\n  Depends: T005")
        self.assertIn("Login", self.check("--summary", "--status", "ready"))


    def test_create_two_plans_from_detached_starter_and_merge_finished_handoffs(self):
        starter = ROOT / "skill/open-project-memory/assets/template"
        self.assertTrue((starter / ".memory/TODO.md").is_file(), "missing project TODO")
        home = self.root.parent / "coordinator"
        shutil.copytree(starter, home)
        self.root, self.mem = home, home / ".memory"
        for key in ("P001", "P002"):
            folder = self.mem / "plans" / f"{key}-work"
            shutil.copytree(self.mem / "templates/named-plan", folder)
            for path in (folder / "PLAN.md", folder / "STATE.md"):
                path.write_text(path.read_text().replace("P000", key).replace("<title>", "Parser")
                                .replace("<goal>", "Ship parser").replace("<acceptance checks>", "Tests pass"))
            with (self.mem / "plans/README.md").open("a") as out:
                out.write(f"| [{key}]({folder.name}/PLAN.md) | Parser |\n")
            tasks(folder, f"- [ ] {key}-T001 Test {key}")
        self.check()
        for key in ("P001", "P002"):
            self.root = home.parent / key
            shutil.copytree(home, self.root)
            folder = self.root / ".memory/plans" / f"{key}-work"
            plan = folder / "PLAN.md"
            plan.write_text(plan.read_text().replace("**Status:** draft", "**Status:** active")
                            .replace("**Owner:** -", f"**Owner:** worker@{key}"))
            path = journal(folder)
            self.assertIn(f"{key}-work/journal/{path.name}", self.check())
        self.root = home
        for key in ("P001", "P002"):
            folder = home.parent / key / ".memory/plans" / f"{key}-work"
            path = journal(folder, "closed")
            state = folder / "STATE.md"
            state.write_text(state.read_text().replace("_none yet_", f"journal/{path.name}"))
            tasks(folder, f"- [x] {key}-T001 Test {key} " + proof(folder, f"{key}-T001"))
            plan = folder / "PLAN.md"
            plan.write_text(plan.read_text().replace("**Status:** active", "**Status:** completed")
                            .replace(f"worker@{key}", "-"))
            shutil.copytree(folder, self.mem / "plans" / folder.name, dirs_exist_ok=True)
        summary = self.check("--summary")
        self.assertEqual(summary.count("1/1 done"), 2)
        self.assertIn("P001-T001", summary)
        self.assertIn("P002-T001", summary)

    def test_kit_rejects_missing_starter_files_even_if_both_copies_agree(self):
        repo = self.root.parent / "kit"
        for name in ("skill", "tools", "template"):
            shutil.copytree(ROOT / name, repo / name)
        for starter in (repo / "template", repo / "skill/open-project-memory/assets/template"):
            (starter / ".memory/templates/named-plan/TODO.md").unlink(missing_ok=True)
        result = subprocess.run([sys.executable, "-B", str(repo / "tools/check_memory.py")],
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("templates/named-plan/TODO.md", result.stdout + result.stderr)


    def test_independent_list_cannot_disappear_when_registry_is_present(self):
        (self.mem / "TODO.md").unlink()
        self.check(error="TODO.md")

    def test_plan_cannot_duplicate_rows_in_its_goal_file(self):
        folder = self.plan()
        with (folder / "PLAN.md").open("a") as out:
            out.write("\n## Tasks\n\n- [ ] T002 Login\n")
        self.check(error="TODO.md")

    def test_unindented_dependency_must_not_look_ready(self):
        tasks(self.mem, "- [ ] T001 Pending\n- [ ] T002 Next\nDepends: T001")
        self.check(error="Depends")

    def test_owner_conflicts_in_one_tree_and_same_scope_recovery(self):
        folder = self.plan(owner="one@main")
        self.plan("P002", "api", owner="two@main", rows="- [ ] T003 Deploy")
        self.check(error="main")
        state = folder / "STATE.md"
        state.write_text(state.read_text().replace("_none yet_", "journal/missing.md"))
        self.check(error="P001-auth/STATE.md")

    def test_paused_handoff_and_blocked_plan_reason_are_visible_in_report(self):
        self.plan(status="paused")
        api = self.plan("P002", "api", status="blocked", rows="- [ ] T003 Deploy")
        with (api / "PLAN.md").open("a") as out:
            out.write("**Reason:** Awaiting credentials\n")
        output = self.check("--summary")
        self.assertIn("Retest parser", output)
        self.assertIn("Awaiting credentials", output)
        self.assertNotIn("Deploy", self.check("--status", "paused"))
        self.assertNotIn("Retest parser", self.check("--status", "blocked"))

    def test_partial_plan_still_reports_its_interrupted_session(self):
        folder = self.plan(owner="one@main")
        journal(folder)
        (folder / "TODO.md").unlink()
        self.index.unlink()
        self.assertIn("P001-auth/journal/2026-12-23-work.md", self.check(error="missing"))


    def test_summary_orders_ready_tasks_by_priority_and_reports_empty_filters(self):
        tasks(self.mem, "- [ ] T001 Taxonomy\n  Priority: low\n- [ ] T002 Docs\n"
                        "- [ ] T003 Fix build\n  Priority: high\n- [ ] T004 API")
        output = self.check("--plan", "global", "--status", "ready")
        self.assertEqual(re.findall(r"^  (T\d+)", output, re.M), ["T003", "T002", "T004", "T001"])
        self.assertIn("No matching tasks", self.check("--status", "paused"))

    def test_ambiguous_stage_or_plan_state_cannot_discard_a_pause(self):
        stage = self.mem / "PLAN.md"
        with stage.open("a") as out:
            out.write("\n**Status:** active\n**Status:** paused\n")
        self.check(error="Status")
        folder = self.plan()
        with (folder / "STATE.md").open("a") as out:
            out.write("**Last session:** journal/unknown.md\n")
        self.check(error="Last session")

    def test_installation_with_registry_still_needs_its_blueprint(self):
        (self.mem / "templates/named-plan/PLAN.md").unlink()
        self.check(error="templates/named-plan/PLAN.md")
