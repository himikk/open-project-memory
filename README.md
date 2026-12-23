# Open Project Memory

**Harness-independent project memory for AI coding agents.** Start a task in
one tool and pick it up in another. The next agent can see what changed, which
checks passed and what to do next, even without the previous conversation.

In your project, [`AGENTS.md`](template/AGENTS.md)
points the agent to a [protocol](template/.memory/PROTOCOL.md), and
[`.memory/`](template/.memory/) holds the project history in Markdown.
Any agent that can read and edit these files can follow the protocol. If your
tool doesn't load `AGENTS.md` automatically, ask it to read that file first.

## Installation for AI agents

When asked to install from this URL, [clone the kit](#get-started) outside
the user's project. Read [`skill/open-project-memory/SKILL.md`](skill/open-project-memory/SKILL.md)
directly. Native skill support is optional.

For a **skill-only install**, copy the entire [skill folder](skill/open-project-memory/)
into your tool's skills directory, including hidden files, and stop.

For **project setup**, inspect the target first, including hidden files.

- **Already installed** — follow the project's `.memory/PROTOCOL.md` and skip setup.
- **Existing instructions, partial memory, plans or handoffs** — show a
  [migration preview](template/.memory/notes/migrating-existing-project.md)
  and wait for approval before editing. Preserve the originals.
- **No agent history** — use the [guarded setup command](skill/open-project-memory/SKILL.md#set-up-a-clean-project)
  to copy `AGENTS.md` and `.memory/` into the project root. Follow the installed protocol
  to fill in the project profile, plan and current state.

[Verify the installation](#validate-an-installation) and report the next action.

## Get started

Clone the kit outside the project where you want to use it.

```sh
git clone https://github.com/himikk/open-project-memory.git
```

Choose how your agent will find the [starter](template/).

- **If your agent supports skills**, copy the entire
  [`skill/open-project-memory/`](skill/open-project-memory/) folder into its skills
  directory. Include the hidden `assets/template/.memory/` folder. The skill
  contains its own copy of the starter.
- **For other agents**, give the agent the path to
  [`SKILL.md`](skill/open-project-memory/SKILL.md) in the clone and ask it to
  follow the setup instructions in that file.

Open the target project. If it already uses Open Project Memory, go to
[Resume work](#resume-work), even when switching tools.

**First setup, including projects with existing code**

> Use Open Project Memory to initialize this project. Check for existing
> agent instructions, plans and handoffs first. If you find any, stop and
> show me a migration preview. Otherwise, use the code, docs and CI to fill
> the project profile and current state. Confirm the first goal with me.

**Moving from another tool**

> Use Open Project Memory to preview migration. Check project files,
> including hidden and ignored directories. Show me what you would keep,
> where each task would go, which plans are paused and what needs checking.
> Flag conflicts and leave all files unchanged.

The [source guide](template/.memory/notes/migrating-existing-project.md#1-inventory-read-only)
covers Codex, Claude Code, OpenCode, Pi (`.pi/`), OmO (`.omo/`), Cursor,
Gemini CLI and GitHub Copilot. After reviewing the preview, ask the agent to
apply the agreed changes. Keep the originals and verify the handoff with
the prompt below in a fresh session.

In Git projects, setup adds `/.memory/` and `/AGENTS.md` to the root
`.gitignore` by default. Existing tracked files stay tracked. To share memory
across clones, explicitly choose which files to version. Keep secrets and
personal data out of memory.

## Resume work

In a fresh session, even with a different agent, try this read-only request.

> Read AGENTS.md and follow the memory protocol. Tell me the current goal,
> what was verified, paused plans, blockers and the next action. Check for
> interrupted work before suggesting where to resume. Leave all files unchanged.

The agent checks the plan and snapshot, then looks for unfinished journals.
An active or closing checkpoint takes priority over the last snapshot.
After you confirm recovery, the agent continues the same journal.

For example, if a session stops after changing a parser but before running
its tests, the checkpoint can name the changed files and the test command.
The next agent checks the working tree, runs the tests and links the results
before marking the task complete.

## Keep several plans without losing your place

For a small project, keep the current milestones in `PLAN.md` and capture
unplanned work in [`TODO.md`](template/.memory/TODO.md). Ask the agent to
handle a standalone task directly. Create a named plan when you want a
separate goal, owner and place to resume.

> Add PostgreSQL support to the project TODO with high priority. Keep
> working on the parser.

> Create a storage plan from T001 and T002. Pause the parser plan,
> then start the storage plan.

> Show blocked tasks across all plans, including their dependencies.
> Leave the files unchanged.

> Resume the parser plan. Check what changed while it was paused.

The [registry](template/.memory/plans/README.md) points to each named plan.
Its folder holds `PLAN.md`, `TODO.md`, `STATE.md`, journals and evidence.
A task keeps its ID when it moves. The overview reads the original rows.
An intentional pause saves a next action and closes the session, so it
won't trigger crash recovery at startup.

For simultaneous work, assign each plan to one writer in a separate
worktree. Coordinate code paths and shared edits. Local memory is ignored
by Git by default, so transfer plan records explicitly before and after the
work. Reports reflect the files available in the current tree.

See [working with plans](template/.memory/notes/working-with-plans.md)
for task syntax, lifecycle rules and handoffs. Existing stage-only projects
can continue unchanged or [adopt the new files](template/.memory/notes/migrating-existing-project.md#5-upgrade-a-stage-only-installation).

## What lives in `.memory/`

| Question | Where to look |
| --- | --- |
| What is the current goal and which tasks are open? | [`PLAN.md`](template/.memory/PLAN.md) |
| What else needs doing? | [`TODO.md`](template/.memory/TODO.md) |
| Which plans can I switch to? | [`plans/`](template/.memory/plans/) and each plan's own state |
| What was the last published state? | [`STATE.md`](template/.memory/STATE.md) |
| Where did work stop? | The `Resume Point` in the [session journal](template/.memory/templates/session.md) |
| Why was a decision made? | [`adr/`](template/.memory/adr/) and [`notes/`](template/.memory/notes/) |
| How was a completed task verified? | [`evidence/`](template/.memory/evidence/) |
| What happened in earlier stages? | [`archive/`](template/.memory/archive/) |

Use **one writer per working tree**. The agent updates the checkpoint after
each logical step and closes the journal after checking the plan, snapshot
and indexes. This relies on the agent following the protocol. The Markdown
files provide no locking or background synchronization.

## Validate an installation

The installed kit needs only Markdown. The optional [validator](tools/check_memory.py)
uses the Python 3.9+ standard library. Run it from the kit checkout, passing the
root of the project you want to inspect.

```sh
python3 tools/check_memory.py --project /path/to/project
```

It checks journal status, the plan registry, task IDs, dependencies, evidence,
local links and stage archives without changing the project. Get an overview
or filter it from the command line.

```sh
python3 tools/check_memory.py --project /path/to/project --summary
python3 tools/check_memory.py --project /path/to/project --summary --status blocked
python3 tools/check_memory.py --project /path/to/project --summary --plan P001 --status open
```

Use `--plan global` for the shared list or `--plan stage` for milestones.
Status filters include `open`, `ready`, `active`, `blocked`, `paused`, `draft`,
`done` and `cancelled`. Counts cover the whole list and exclude cancellations.

## Develop the kit

Edit [`template/`](template/) first and mirror changes into
[`skill/open-project-memory/assets/template/`](skill/open-project-memory/assets/template/).
Run both checks from the repository root.

```sh
python3 tools/check_memory.py
python3 -B -m unittest discover -s tools
```

These checks work in a fresh clone. This repository keeps its own root
`AGENTS.md` and `.memory/` local. To use the kit here, initialize them from
the starter and fill in the project profile, plan and snapshot.

[MIT License](LICENSE) · [himikk](https://github.com/himikk) · [Report an issue](https://github.com/himikk/open-project-memory/issues)
