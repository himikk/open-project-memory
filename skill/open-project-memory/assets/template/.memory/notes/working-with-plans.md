# Working with plans

All paths start at `.memory/`. Follow [the protocol](../PROTOCOL.md) for every
session. The user can speak naturally. The agent maintains the files.

## Choose a scope

| Request | Source of truth | State, journal and evidence |
| --- | --- | --- |
| Continue the current stage | `PLAN.md` under `## Tasks` | Project root |
| Remember something for later or do a small standalone task | `TODO.md` | Project root |
| Work on an independent goal | `plans/P001-auth/TODO.md` | That plan directory |

Use the stage alone for a simple project. Add a named plan when work needs
its own goal, pause point or owner. The optional registry in `plans/README.md`
contains links. Read the referenced plan headers for current status and
ownership. Select the plan the user names, or the unique match for the task
ID. If the choice affects a write and is ambiguous, ask. A request to see
tasks or compare plans is read-only.

## Create a plan

1. As the project coordinator, open a root session. Reserve an unused ID in
   sequence from `P001`, including archived IDs. Agree on scope and acceptance
   checks. Use a short lowercase slug and a previously absent directory.
2. Copy the complete `templates/named-plan/` directory to e.g.
   `plans/P001-auth/`. Replace `P000` in PLAN and STATE with the ID. Fill
   the title, goal, acceptance checks, date and first action. Keep the
   initial status `draft` and owner `-`. Add new tasks or move existing ones.
3. Append one row to `plans/README.md`. Substitute the actual slug in
   `| [P001](P001-<slug>/PLAN.md) | Authentication |`. Verify the directory,
   ID and link before closing. On retry inspect any partial copy and the
   registry first. Never overwrite another plan or allocate a second ID for
   the same interrupted operation.
4. Close the setup session. To start, verify ownership, set the plan to
   `active`, record its owner and open its own journal. No stage transition
   is needed. Use the root project templates for sessions and evidence.

## Keep each task in one place

Use a single `## Tasks` heading in each TODO. Put one checkbox and a title
on the first line. Optional attributes belong on separate indented lines.

```markdown
- [ ] T001 Confirm the public API
  Priority: high
- [ ] P001-T001 Add the parser
  Depends: T001, P002-T003
- [!] P001-T002 Run the integration tests
  Reason: Waiting for a test environment
```

- The coordinator allocates project IDs such as `T001`. For new work issued
  independently in P001 use `P001-T001`, then `P001-T002`, etc. Use at least
  three digits per number. Check all lists, including moved and archived work.
  Never renumber or reuse an ID. Stage milestones keep their original
  `S0-01` form and stay in the stage record. They can depend on TODO tasks
  and vice versa. A reference to a task by ID is enough.
- Priority is `high`, `medium` (default) or `low`. Prefer high priority among
  ready tasks, then list order, subject to the user's instructions.
  Use `Depends` for comma-separated IDs. Check the original rows across
  scopes before starting or finishing. Missing IDs and cycles need repair.
  Only verified `[x]` satisfies a dependency. Cancellation leaves its
  dependents blocked until the relationship is explicitly resolved.
- Use the [same marks](../README.md#task-statuses-in-planmd-and-todomd)
  everywhere. Mark work `[~]` when starting. Record a reason for `[!]`
  or `[-]`. For `[x]` write proof in the owning scope's `evidence/`,
  index it there and link it on the row, e.g.
  `[proof](evidence/<date>-parser.md)`. Each subtask needs its own link.
  Global tasks can finish without creating a named plan.
- For “remember this for later”, append a pending item in the requested
  scope without changing the current goal. During a named session, coordinate
  a shared write first. Log the change and any pending handoff in that
  session. If the coordinator is elsewhere, send the item through the agreed
  handoff and confirm insertion before reporting it added.

## Move tasks or split off a new plan

Coordinate both lists under one writer. For a new plan, use the creation
steps above. First record source, destination, IDs, original rows and any
link changes in the coordinator's journal. Check dependencies and ownership.
Keep the ID, status, priority, history and children together. Copy the row
to the destination, rebase relative links, compare it with the original,
then remove the source row. Link the move journal from the destination's
notes or task continuation so history remains traceable. Preserve old proofs.
For a verified task, recheck the result and index a local proof referencing
the original before publishing the move. Keep terminal plans immutable.

After interruption, reconcile both lists by ID using the journal. If both
copies match, finish the transfer once. Recover a missing row from the logged
original. Stop on conflicting edits. Verify one row per ID before closing.

## Pause, switch and resume

- A plan can be `draft`, `active`, `paused`, `blocked`, `completed`,
  `cancelled` or `archived`. Set `**Reason:**` for blocked or cancelled
  plans. An idle plan has `**Owner:** -`. Only active plans can have an
  assigned writer. Keep the root stage active by default. It also accepts
  `**Status:** paused` or `blocked` in PLAN. Its archive follows protocol §4.
- To interrupt deliberately, record changed paths, outstanding edits,
  blockers, checks and a concrete `**Next action:**` in the scope's STATE.
  Enter `closing` first and retain the handoff in the journal until verified.
  Set status to `paused`, release the owner and close normally. Preserve task
  marks. Open the next session only after closing the first. Keep unrelated
  edits isolated. Never discard work to switch plans.
- A paused plan with a closed journal waits silently. When asked to resume,
  read its state and last outcome, compare the actual tree, review new
  decisions and dependencies, and recheck stale results. Claim the plan,
  change status to `active` and start a fresh session. An unfinished journal
  always takes precedence, including an interrupted pause. Confirm recovery
  and reuse that journal. Never invent a `paused` journal phase.
- For blocked work record how to unblock it. When closing as completed,
  verify the definition of done and at least one result. Complete or
  explicitly cancel every remaining row before completion or cancellation.
  Release the owner and close. Archive a terminal named plan by changing
  its status to `archived` in place. Keep its registry row, proofs and
  task IDs. Other plans and the shared TODO continue independently.

## Work in parallel

Use one writer per plan and **one writer per working tree**. Coordinate
claims before work. Record a single `**Owner:** agent@tree` label in each
assigned active plan, e.g. `codex@auth`. Use short aliases with letters,
digits, dots, underscores or hyphens. Ownership is a human or host agreement.
A Markdown field cannot lock files or detect a writer on another machine.

1. Choose one coordinator for registry entries, project TODO, root stage,
   shared decisions and transfers. Agree on disjoint code paths, IDs,
   plan owners and a baseline. Close any setup sessions before branching.
2. Give each writer a separate worktree and a consistent baseline. Locally
   ignored memory needs an explicit copy or handoff. Never assume a Git
   checkout includes it. Each writer updates only its assigned plan folder
   and code paths. Coordinate shared changes through the designated writer.
3. Before handing over a plan, stop the old writer and verify the journal.
   After merging code, reconcile each changed plan against the baseline.
   Transfer only the agreed changes, including local journals and proofs.
   Preserve unrelated edits. Resolve competing IDs or owners and validate
   dependencies, links, tests and state before resuming.
4. A report covers the visible snapshot. Disclose pending handoffs. Do not
   infer live progress in other worktrees from stale files.

## Show progress without writing

Read the stage rows, project TODO and registered plan lists once. Include
each ID once with its plan, priority, status and blockers. Within each scope
list high priority first and preserve list order for ties. Count verified
rows over all non-cancelled rows per list. Show the plan's status and owner.
Leave archived stages out of current totals. Keep their IDs available when
resolving dependencies.

For unfinished rows show the plan's paused, blocked or draft state first.
Otherwise show blocked for an explicit block or an unmet dependency,
active for `[~]`, and ready for other pending tasks. Completed and cancelled
rows keep those outcomes. Filter on request. Do not copy rows into a
second dashboard or create a journal for a report.
