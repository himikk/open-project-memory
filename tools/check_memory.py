#!/usr/bin/env python3

"""Check the kit repository or use --project PATH for an installed Markdown workspace."""

import argparse
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from graphlib import CycleError, TopologicalSorter
import os
import re
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--project", type=Path, help="check an installed project without the packaging checks")
parser.add_argument("--summary", action="store_true", help="show progress and tasks without writing files")
parser.add_argument("--plan", help="limit the summary to stage, global or a plan ID such as P001")
parser.add_argument("--status", choices=("all", "open", "ready", "active", "blocked", "paused",
                                         "draft", "done", "cancelled"), help="filter by effective task status")
args = parser.parse_args()
project = args.project
show_summary = args.summary or args.plan or args.status
ROOT = project.resolve() if project else Path(__file__).resolve().parent.parent
MEMORY = ROOT / ".memory"
validate_local = project is not None or os.path.lexists(MEMORY)
validate_agents = validate_local or os.path.lexists(ROOT / "AGENTS.md")
errors = []
checks = 0


def check(condition, message):
    global checks
    checks += 1
    if not condition:
        errors.append(message)


def read(relative):
    return (ROOT / relative).read_text(encoding="utf-8")


def compare(left, right, label):
    check(left == right, f"{label} differs")


def index_structure(value):
    result = []
    header_seen = False
    for line in value.splitlines():
        if line.startswith("|"):
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if not header_seen:
                result.append("header: " + " | ".join(cells))
                header_seen = True
            elif all(cell and set(cell) <= {"-", ":"} for cell in cells):
                normalized = [re.sub(r"-+", "-", cell) for cell in cells]
                result.append("separator: " + " | ".join(normalized))
            continue
        result.append(line.rstrip())
    return "\n".join(result).strip()


required_memory = [
    ".memory/PROTOCOL.md",
    ".memory/README.md",
    ".memory/STATE.md",
    ".memory/PLAN.md",
    ".memory/adr/README.md",
    ".memory/notes/README.md",
    ".memory/evidence/README.md",
    ".memory/archive/README.md",
    *(f".memory/templates/{name}.md" for name in ("adr", "evidence", "note", "plan", "session", "stage-archive")),
]

# The package must ship the extension even when older installations lack it.
plan_files = [
    ".memory/TODO.md", ".memory/plans/README.md", ".memory/notes/working-with-plans.md",
    *(f".memory/templates/named-plan/{name}"
      for name in ("PLAN.md", "STATE.md", "TODO.md", "journal/README.md", "evidence/README.md")),
]

if validate_agents:
    check((ROOT / "AGENTS.md").is_file(), "missing AGENTS.md")
if validate_local:
    for relative in required_memory:
        check((ROOT / relative).is_file(), f"missing {relative}")
if (ROOT / "AGENTS.md").is_file():
    check(".memory/PROTOCOL.md" in read("AGENTS.md"), "AGENTS.md must point to .memory/PROTOCOL.md")
if errors:
    for error in errors:
        print(f"FAIL: {error}")
    raise SystemExit(1)

markdown_files = list(MEMORY.rglob("*.md")) if validate_local else []
if not project:
    for relative in ("AGENTS.md", *required_memory, *plan_files):
        check((ROOT / "template" / relative).is_file(), f"missing template/{relative}")
    if errors:
        raise SystemExit("\n".join(errors))

    for base in (ROOT, ROOT / "template"):
        for name in ("CLAUDE.md", "GEMINI.md"):
            path = base / name
            label = path.relative_to(ROOT)
            check(not os.path.lexists(path), f"{label} should not exist")

    template_agents = read("template/AGENTS.md")
    marker = "\n## Project\n"
    check(marker in template_agents, "template/AGENTS.md missing ## Project section")
    if validate_agents:
        root_agents = read("AGENTS.md")
        check(marker in root_agents, "root AGENTS.md missing ## Project section")
        if marker in root_agents and marker in template_agents:
            compare(
                root_agents.split(marker, 1)[0],
                template_agents.split(marker, 1)[0],
                "AGENTS.md outside ## Project",
            )
        check("<...>" not in root_agents, "root AGENTS.md still contains placeholders")
        check(len(root_agents.splitlines()) <= 40, "root AGENTS.md exceeds 40 lines")
        markdown_files.append(ROOT / "AGENTS.md")

    if validate_local:
        shared = [
            ".memory/PROTOCOL.md",
            ".memory/notes/search-hidden-directories.md",
            ".memory/notes/migrating-existing-project.md",
            ".memory/notes/working-with-plans.md",
        ]
        shared.extend(
            str(path.relative_to(ROOT))
            for path in sorted((MEMORY / "templates").rglob("*.md"))
        )
        for relative in shared:
            template_path = ROOT / "template" / relative
            check(template_path.is_file(), f"missing template/{relative}")
            check((ROOT / relative).is_file(), f"missing {relative}")
            if template_path.is_file() and (ROOT / relative).is_file():
                compare(read(relative), template_path.read_text(encoding="utf-8"), relative)

        root_memory = read(".memory/README.md").split("\n## Template\n", 1)[0]
        root_memory = re.sub(r"\s+\(ADR-\d{4}\)", "", root_memory)
        compare(root_memory.strip(), read("template/.memory/README.md").strip(), "shared .memory/README.md")

        for relative in (
            ".memory/adr/README.md",
            ".memory/notes/README.md",
            ".memory/evidence/README.md",
            ".memory/archive/README.md",
            ".memory/plans/README.md",
        ):
            if not (ROOT / relative).is_file():
                check(False, f"missing {relative}")
                continue
            compare(
                index_structure(read(relative)),
                index_structure(read("template/" + relative)),
                relative + " structure",
            )

        for relative in (".memory/STATE.md", ".memory/PLAN.md"):
            value = read(relative)
            check("YYYY-MM-DD" not in value, f"{relative} still contains a date placeholder")
            check("<...>" not in value, f"{relative} still contains placeholders")

    for relative in ("template/AGENTS.md", "template/.memory/STATE.md"):
        limit = 40 if Path(relative).name == "AGENTS.md" else 80
        count = len(read(relative).splitlines())
        check(count <= limit, f"{relative} has {count} lines; limit is {limit}")


    check("<what this project is, one line>" in template_agents, "template project purpose placeholder is missing")
    check("**Updated:** YYYY-MM-DD" in read("template/.memory/STATE.md"), "template STATE.md date placeholder is missing")
    check("**Started:** YYYY-MM-DD" in read("template/.memory/PLAN.md"), "template PLAN.md date placeholder is missing")

    skill_root = ROOT / "skill/open-project-memory"
    skill_entry = skill_root / "SKILL.md"
    check(skill_entry.is_file(), "missing skill/open-project-memory/SKILL.md")

    template_root = ROOT / "template"
    bundled_template = skill_root / "assets/template"
    template_files = {path.relative_to(template_root) for path in template_root.rglob("*") if path.is_file()}
    bundled_files = {path.relative_to(bundled_template) for path in bundled_template.rglob("*") if path.is_file()}
    missing = sorted(str(path) for path in template_files - bundled_files)
    extra = sorted(str(path) for path in bundled_files - template_files)
    check(not missing and not extra, f"bundled starter has missing files {missing} and extra files {extra}")
    check(not any(path.is_symlink() for path in skill_root.rglob("*")), "skill package contains symbolic links")
    for path in sorted(template_files & bundled_files):
        compare((template_root / path).read_bytes(), (bundled_template / path).read_bytes(), f"bundled starter file {path}")

    if skill_entry.is_file():
        markdown_files.append(skill_entry)
    markdown_files.extend((ROOT / "template").rglob("*.md"))


def markdown_prose(path):
    """Keep quoted command output from supplying links, fields or task rows."""
    lines = []
    fence = ""
    for line in path.read_text(encoding="utf-8").splitlines(keepends=True):
        marker = re.match(r" {0,3}(`{3,}|~{3,})(.*)", line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ""
        elif marker and (marker[1][0] == "~" or "`" not in marker[2]):
            fence = marker[1]
        else:
            lines.append(line)
    return "".join(lines)


link_pattern = re.compile(r"(?<!!)\[[^\]]*\]\(([^)]+)\)")
for path in markdown_files:
    value = markdown_prose(path)
    for match in link_pattern.finditer(value):
        parts = match.group(1).split()
        if not parts:
            check(False, f"empty link in {path.relative_to(ROOT)}")
            continue
        target = parts[0].strip("<>")
        if target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        target = target.split("#", 1)[0]
        if not target or "<" in target:
            continue
        check((path.parent / target).resolve().exists(), f"broken link in {path.relative_to(ROOT)}: {target}")


def section(text, title):
    match = re.search(rf"^## {re.escape(title)}[ \t]*$([\s\S]*?)(?=^## |\Z)", text, re.M)
    return match[1].strip() if match else ""


def field(text, label):
    match = re.search(rf"^(?:- )?\*\*{re.escape(label)}:\*\*[ \t]*(.*)$", text, re.M)
    return match[1].strip() if match else ""


def single_field(text, label, location, default=None):
    count = len(re.findall(rf"^(?:- )?\*\*{re.escape(label)}:\*\*", text, re.M))
    if not count and default is not None:
        return default
    value = field(text, label)
    check(count == 1 and bool(value), f"{location}: expected one {label}")
    return value


def content(path):
    # A template comment or placeholder cannot complete an action or an outcome.
    return re.sub(r"<!--.*?-->|<[^>\n]+>", "", markdown_prose(path), flags=re.S)


def check_journals(state, base=MEMORY):
    """Resolve Last session relative to its own state file, even for identical journal names."""
    snapshot = (base / "STATE.md").relative_to(MEMORY)
    last = single_field(state, "Last session", snapshot).strip("`")
    link = link_pattern.fullmatch(last)
    if link:
        last = link[1].split("#", 1)[0]
    pending, closed = {}, {}
    for path in sorted((base / "journal").glob("????-??-??-*.md")):
        name = path.relative_to(base).as_posix()
        location = path.relative_to(MEMORY)
        text = content(path)
        resume = section(text, "Resume Point")
        outcome = section(text, "Outcome")
        phase = field(resume, "Phase")
        if re.search(r"^(?:- )?\*\*Phase:\*\*", resume, re.M):
            check(bool(phase) and len(re.findall(r"^(?:- )?\*\*Phase:\*\*", resume, re.M)) == 1,
                  f"{location}: ambiguous checkpoint phase")
        if not phase:
            # Older journals used Outcome alone and could retain a stale checkpoint.
            if outcome:
                closed[name] = None
            elif resume and resume != "Session finished, see Outcome.":
                pending[name] = "legacy"
            else:
                check(False, f"{location}: missing checkpoint and Outcome")
            continue
        if phase in ("active", "closing"):
            pending[name] = phase
            check(bool(field(resume, "Next action")), f"{location}: missing Next action")
        elif phase == "closed":
            check(bool(outcome), f"{location}: missing Outcome")
            check("Session finished, see Outcome." in resume, f"{location}: unfinished Resume Point")
            try:
                closed[name] = datetime.strptime(field(resume, "Closed"), "%Y-%m-%dT%H:%M:%SZ")
            except ValueError:
                check(False, f"{location}: missing or invalid UTC close time")
        else:
            check(False, f"{location}: unknown phase {phase}")

    for name, phase in pending.items():
        print(f"Review {phase} session: {(base / name).relative_to(MEMORY)}")
    # A closing writer can crash before OR after STATE was replaced.
    if pending.get(last) == "closing":
        return pending
    if not closed:
        check(last == "_none yet_", f"{snapshot}: expected Last session _none yet_")
        return pending
    check(last in closed, f"{snapshot}: Last session {last!r} is not a completed journal")
    stamped = {name: stamp for name, stamp in closed.items() if stamp}
    if stamped:
        newest = max(stamped, key=stamped.get)
        check(stamped.get(last) == stamped[newest], f"{snapshot}: stale Last session, check {newest}")
    return pending


def local_links(path, text):
    return {(path.parent / target.split("#")[0]).resolve() for target in link_pattern.findall(text)
            if target and not target.startswith(("#", "http:", "https:", "mailto:"))}


def indexed_files(folder, base=MEMORY):
    index = base / folder / "README.md"
    for row in content(index).splitlines():
        row = row.lstrip()
        if row.startswith("|"):
            # Count archive entries by the Stage cell, ignoring citations in the outcome.
            entry = row.split("|", 2)[1] if folder == "archive" else row
            yield from local_links(index, entry)


def task_rows(plan):
    """Keep indented proof links and reasons with their nearest enclosing task."""
    rows = []
    parents = []
    for line in section(plan, "Tasks").expandtabs(4).splitlines():
        body = line.lstrip(" ")
        indent = len(line) - len(body)
        while parents and indent <= parents[-1][0]:
            parents.pop()
        match = re.fullmatch(r"[-+*] +\[(.)\] +(.*)", body)
        if match:
            lines = [match[2]]
            rows.append((match[1], lines))
            parents.append((indent, lines))
        elif parents:
            parents[-1][1].append(line)
    return [(status, "\n".join(lines)) for status, lines in rows]


def indexed_proofs(base):
    proofs = {}
    for path in indexed_files("evidence", base):
        if path.parent != base / "evidence" or not path.is_file() or path.name == "README.md":
            continue
        text = content(path)
        if re.match(r"Done\b", section(text, "Verdict")):
            proofs[path] = {key.strip() for key in field(text, "Tasks").split(",")}
    return proofs


@dataclass
class Task:
    key: str
    mark: str
    title: str
    priority: str
    dependencies: tuple
    reason: str


@dataclass
class Plan:
    name: str
    status: str
    owner: str
    tasks: list
    detail: str = ""


def plan_detail(key, status, plan, state):
    if status == "paused":
        action = single_field(state, "Next action", key)
        return f"resume with {action}"
    if status in ("blocked", "cancelled"):
        return single_field(plan, "Reason", key)
    return ""


def task_option(text, label, default, location):
    values = re.findall(rf"^[ \t]*{label}:[ \t]*(.*)$", text, re.M)
    check(len(values) <= 1, f"{location}: duplicate {label}")
    return values[0].strip() if values else default


def read_tasks(path, proofs, stage=None, terminal=False):
    """Use one proof and subtask contract for milestones and both kinds of TODO."""
    text = content(path)
    rows = task_rows(text)
    name = path.relative_to(MEMORY)
    if stage is None:
        check(len(re.findall(r"^## Tasks[ \t]*$", text, re.M)) == 1, f"{name}: expected one Tasks section")
        boxes = re.findall(r"^[ \t]*[-+*] +\[[^]\n]*\](?=\s|$)", text, re.M)
        check(len(boxes) == len(rows), f"{name}: malformed task or task outside Tasks")
        for label in ("Priority", "Depends", "Reason"):
            pattern = rf"^[ \t]*{label}:"
            attached = sum(len(re.findall(pattern, body, re.M)) for _, body in rows)
            check(attached == len(re.findall(pattern, text, re.M)), f"{name}: indent {label} under its task")
    else:
        check(bool(rows), f"{name}: no tasks")

    tasks = []
    pattern = rf"S{stage}-[0-9]+" if stage is not None else r"(?:P[0-9]{3,}-)?T[0-9]{3,}"
    for mark, body in rows:
        first = body.splitlines()[0].split(maxsplit=1) if body else []
        key = first[0] if first else ""
        label = f"{name}: {key}"
        check(bool(re.fullmatch(pattern, key)), f"{name}: missing or invalid task ID in {body}")
        check(len(first) == 2, f"{label} needs a title")
        check(mark in ("x-" if terminal else " ~x!-"), f"{name}: invalid status [{mark}] for {key}")
        reason = re.search(r"\bReason:[ \t]*(\S[^\n]*)", body)
        if mark in "-!":
            check(bool(reason), f"{label} needs a reason")
        if mark == "x":
            check(any(key in proofs.get(link, set()) for link in local_links(path, body)),
                  f"{label} needs indexed evidence with matching Tasks and Done verdict: {body}")

        priority = task_option(body, "Priority", "medium", label)
        check(priority in ("low", "medium", "high"), f"{label}: invalid Priority {priority!r}")
        depends = task_option(body, "Depends", None, label)
        deps = tuple(item.strip() for item in depends.split(",")) if depends is not None else ()
        check("" not in deps and len(set(deps)) == len(deps), f"{label}: invalid Depends")
        tasks.append(Task(key, mark, first[1] if len(first) == 2 else "", priority, deps,
                          reason[1] if reason else ""))
    return tasks


def check_stages(state, proofs, plans):
    """Preserve the single stage and immutable archive format used by existing projects."""
    archives = Counter(indexed_files("archive"))
    stages = set()
    history = []
    for path in [MEMORY / "PLAN.md", *sorted((MEMORY / "archive").glob("????-??-??-*.md"))]:
        plan = content(path)
        header = re.search(r"^# Plan: Stage (\d+)\b", plan, re.M)
        if not header:
            check(False, f"{path.name}: missing stage number")
            continue
        number = header[1]
        check(number not in stages, f"{path.name}: duplicate stage {number}")
        stages.add(number)
        archived = path.parent == MEMORY / "archive"
        rows = read_tasks(path, proofs, stage=number, terminal=archived)
        if not archived:
            check(field(state, "Stage").split()[:1] == [number], "STATE.md and PLAN.md disagree on stage")
            status = single_field(plan, "Status", path.name, default="active")
            check(status in ("active", "paused", "blocked"), f"PLAN.md: invalid Status {status}")
            detail = plan_detail("stage", status, plan, state)
            plans["stage"] = Plan(f"Stage {number}", status, "-", rows, detail)
            continue

        history.extend(rows)
        check(path.name.endswith(f"-stage-{number}.md"), f"{path.name}: archive name and stage disagree")
        check(archives[path] > 0, f"{path.name}: missing archive index row")
        check(archives[path] <= 1, f"{path.name}: duplicate archive index row for stage {number}")
        closure = field(section(plan, "Stage results"), "Evidence")
        covered = {key for link in local_links(path, closure) for key in proofs.get(link, ()) if key}
        check(bool(covered), f"{path.name}: missing stage closure evidence for stage {number}")
        unknown = covered - {task.key for task in rows}
        check(not unknown, f"{path.name}: stage closure evidence names unknown tasks: {', '.join(sorted(unknown))}")
    return history


def plan_folders():
    directory = MEMORY / "plans"
    if not directory.is_dir():
        check(not directory.exists(), "plans must be a directory")
        return
    index = directory / "README.md"
    check(index.is_file(), "missing plans/README.md")
    entries = Counter()
    registry = content(index) if index.is_file() else ""
    for line in registry.splitlines():
        if line.lstrip().startswith("|"):
            cell = line.strip().split("|")[1].strip()
            if cell.startswith("["):
                match = re.fullmatch(r"\[(P[0-9]{3,})\]\(([^)]+)/PLAN\.md\)", cell)
                check(bool(match), f"plans/README.md: invalid plan entry {cell}")
                if match:
                    entries[match[1], match[2]] += 1
    seen = set()
    for folder in sorted(directory.iterdir()):
        if not folder.is_dir():
            continue
        match = re.fullmatch(r"(P[0-9]{3,})-[a-z0-9]+(?:-[a-z0-9]+)*", folder.name)
        if not match or folder.is_symlink():
            check(False, f"invalid plan directory {folder.name}")
            continue
        key = match[1]
        check(key not in seen, f"duplicate plan {key}")
        seen.add(key)
        check(entries.pop((key, folder.name), 0) == 1, f"{folder.name}: expected one matching registry entry")
        missing = [part for part in ("PLAN.md", "STATE.md", "TODO.md", "evidence/README.md")
                   if not (folder / part).is_file()]
        if not (folder / "journal").is_dir():
            missing.append("journal/")
        check(not missing, f"{folder.name}: missing {', '.join(missing)}")
        yield key, folder, missing
    for key, name in entries:
        check(False, f"plans/README.md: {key} has no matching plan at {name}")


def check_named_plan(key, folder, state, pending):
    plan = content(folder / "PLAN.md")
    check(not re.search(r"^[ \t]*[-+*] +\[.\] ", plan, re.M), f"{key}: keep task rows in TODO.md")
    header = re.search(rf"^# Plan: {key} — (.+)$", plan, re.M)
    check(bool(header), f"{folder.name}: plan title must identify {key}")
    check(single_field(state, "Plan", key) == key, f"{folder.name}: STATE.md must identify {key}")
    check(len(state.splitlines()) <= 80, f"{folder.name}: STATE.md exceeds 80 lines")
    single_field(plan, "Goal", key)
    single_field(plan, "Definition of done", key)
    status = single_field(plan, "Status", key)
    owner = single_field(plan, "Owner", key)
    terminal = status in ("completed", "cancelled", "archived")
    check(terminal or status in ("draft", "active", "paused", "blocked"), f"{key}: invalid Status {status!r}")
    check(owner == "-" or bool(re.fullmatch(r"[\w.-]+@[\w.-]+", owner)), f"{key}: expected one Owner or -")
    detail = plan_detail(key, status, plan, state)
    if "active" in pending.values():
        check(status == "active" and owner != "-", f"{key}: active journal needs active plan and Owner")
    if status != "active":
        check(owner == "-", f"{key}: release Owner on {status}")
    rows = read_tasks(folder / "TODO.md", indexed_proofs(folder), terminal=terminal)
    if status == "draft":
        check(all(task.mark != "~" for task in rows), f"{key}: draft has an active task")
    if status == "completed":
        check(any(task.mark == "x" for task in rows), f"{key}: completion needs verified work")
    return Plan(header[1] if header else key, status, owner, rows, detail)


def check_named_plans(plans, pending):
    writers = {}
    for key, folder, missing in plan_folders():
        # A partial plan creation or transfer must not hide an interrupted session.
        state = content(folder / "STATE.md") if "STATE.md" not in missing else ""
        journals = check_journals(state, folder)
        pending.extend((folder / name).relative_to(MEMORY) for name in journals)
        if missing:
            continue
        plan = check_named_plan(key, folder, state, journals)
        plans[key] = plan
        if "@" in plan.owner:
            agent, tree = plan.owner.split("@", 1)
            check(writers.setdefault(tree, agent) == agent, f"{tree}: conflicting plan writers")


def check_dependencies(plans, history):
    # Archived milestones can still satisfy live dependencies.
    tasks = {}
    for task in history + [task for plan in plans.values() for task in plan.tasks]:
        check(task.key not in tasks, f"duplicate task {task.key}")
        tasks[task.key] = task
    graph = TopologicalSorter()
    for task in tasks.values():
        graph.add(task.key, *task.dependencies)
        for key in task.dependencies:
            check(key in tasks, f"{task.key}: unknown dependency {key}")
            if key in tasks and task.mark in "~x":
                check(tasks[key].mark == "x", f"{task.key}: unfinished dependency {key}")
    try:
        graph.prepare()
    except CycleError as exc:
        check(False, "dependency cycle: " + " -> ".join(exc.args[1]))
    return tasks


def effective_status(task, plan, tasks):
    if task.mark in "x-":
        return "done" if task.mark == "x" else "cancelled"
    if plan.status in ("paused", "draft", "blocked"):
        return plan.status
    if task.mark == "!" or any(tasks[key].mark != "x" for key in task.dependencies):
        return "blocked"
    return "active" if task.mark == "~" else "ready"


def print_summary(plans, tasks):
    printed = False
    for key, plan in plans.items():
        if args.plan and key != args.plan:
            continue
        done = sum(task.mark == "x" for task in plan.tasks)
        total = sum(task.mark != "-" for task in plan.tasks)
        lines = []
        priority = {"high": 0, "medium": 1, "low": 2}
        for task in sorted(plan.tasks, key=lambda row: priority[row.priority]):
            status = effective_status(task, plan, tasks)
            if args.status == "open" and status in ("done", "cancelled"):
                continue
            if args.status not in (None, "all", "open", status):
                continue
            detail = f" | depends on {', '.join(task.dependencies)}" if task.dependencies else ""
            if task.reason and task.reason not in task.title:
                detail += f" | {task.reason}"
            lines.append(f"  {task.key} | {status} | {task.priority} | {task.title}{detail}")
        if lines or args.status in (None, "all"):
            printed = True
            detail = f" | {plan.detail}" if plan.detail else ""
            print(f"\n{key} | {plan.name} | {plan.status} | {done}/{total} done | owner {plan.owner}{detail}")
            for line in lines:
                print(line)
    if not printed:
        print("No matching tasks.")


plans = {}
tasks = {}
if validate_local:
    state = content(MEMORY / "STATE.md")
    check(len(state.splitlines()) <= 80, "STATE.md exceeds 80 lines")
    pending = list(check_journals(state))
    proofs = indexed_proofs(MEMORY)
    history = check_stages(state, proofs, plans)
    inbox = MEMORY / "TODO.md"
    if (MEMORY / "plans").exists():
        for relative in plan_files:
            check((ROOT / relative).is_file(), f"missing {relative}")
    elif inbox.exists():
        check(inbox.is_file(), "missing TODO.md")
    plans["global"] = Plan("Project TODO", "active", "-", read_tasks(inbox, proofs) if inbox.is_file() else [])
    check_named_plans(plans, pending)
    check(len(pending) <= 1, "multiple unfinished sessions: " + ", ".join(map(str, pending)))
    tasks = check_dependencies(plans, history)
    if args.plan:
        check(args.plan in plans, f"unknown plan {args.plan}")
elif show_summary:
    check(False, "no local memory to summarize, use --project PATH")

if errors:
    for error in errors:
        print(f"FAIL: {error}")
    print(f"Validation failed: {len(errors)} error(s) across {checks} checks.")
    raise SystemExit(1)

if show_summary:
    print_summary(plans, tasks)

print(f"OK: {checks} checks passed.")
