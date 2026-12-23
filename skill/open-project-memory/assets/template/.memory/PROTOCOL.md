# Agent protocol

Paths are relative to `.memory/` unless stated otherwise. See `README.md` for the
layer map. Use the actual working tree to verify every recovery.

## 1. Initialization (mandatory, before any work)

1. Read project `STATE.md` and the goal and open milestones in `PLAN.md`.
   Check `TODO.md` for standalone tasks and `plans/README.md` for independent
   plans when present. For a named plan read its PLAN, STATE and TODO.
   The owning list determines task status and order. Follow
   [working with plans](notes/working-with-plans.md) for lists, scope selection,
   moves, pause, handoff and reports. Older installations can use the stage alone.
2. Search `adr/README.md` for the relevant decisions. Open their current records.
   Consult notes, older logs, proof and archives only as needed.
3. Check all dated journal files in this worktree for an unfinished session,
   including `plans/*/journal/` even if a registry update was interrupted.
   Read the phase in `## Resume Point`, then the checkpoint of each candidate.
   A phase of `active` or `closing` takes priority over STATE even with an Outcome.
   Skip closed logs. Never select by slug, suffix or file modification time.
   For legacy files without a phase, a real Outcome indicates completion.
   Ignore HTML comments and unfilled placeholders. An empty Outcome with a
   populated checkpoint requires review. Flag ambiguous files for reconciliation.
4. With no unfinished work, read the Outcome, Open Questions and Next Steps of
   the selected scope's **Last session**. A new starter has none. A deliberately
   paused plan with a closed journal waits until requested. If the pointer is stale,
   reconcile it against UTC close times. Resolve ties or uncertain legacy order
   using actual changes and user confirmation. Avoid loading entire logs.

Report the current stage, next task and blockers briefly. If the request changes
the plan, agree on the new scope. For inspection, reporting or migration inventory,
stop after answering. **Read-only requests never write to the target**, including
the journal, plan, snapshot and indexes.

### One writer per working tree and per plan

Before editing, establish exclusive ownership of the working tree. Coordinate
writers or use separate worktrees. A journal is a checkpoint, not a lock.
If another writer is active, wait or use another worktree. On merge, reconcile
IDs, indexes and the current snapshot before resuming.

Claim each named plan with a single owner before writing. Use separate trees
for simultaneous writers on different plans. Coordinate changes to the root,
registry, shared notes and decisions. Never take over another live writer's plan.

For unfinished work, inspect affected files, including untracked and staged
changes (`git status --short`, `git diff`, `git diff --cached` where available).
Report differences and confirm the session to resume. Never guess among multiple
candidates. Resolve competing sessions with the user before writing. Continue
the **same** file and append "Session resumed YYYY-MM-DD". Resume `active` at
its Next action. For `closing`, reconcile the remaining writes in sections 3–4.
If resuming a legacy entry, set its phase in the checkpoint.

### Git and local memory

When setting up local memory in a Git repository, add `/.memory/` and
`/AGENTS.md` to the root `.gitignore` by default. Keep existing ignore rules.
If Git is initialized after memory setup, add the rules before staging files.
The user can choose to share either through Git.

Verify with `git check-ignore -v --no-index -- .memory/PROTOCOL.md AGENTS.md`
and check tracked files with `git ls-files -- .memory AGENTS.md`. Ignore rules
leave tracked files and commit history intact. Confirm that existing tracked
files should become local before removing them from the index. Keep them on disk.

## 2. During work

Use the root of `.memory/` for stages, the shared TODO and coordination. Use the
named plan directory for its PLAN, TODO, STATE, journal and evidence. Resolve
Last session and proof links locally. Templates, ADRs and notes stay shared.
Keep one journal in the selected scope for the entire session.

- For a new writing session create `journal/YYYY-MM-DD-<slug>.md` exclusively
  from `templates/session.md`. The filename identifies a session within its
  scope. Include the plan directory in cross-plan references. On a
  collision use the next free suffix `-2`, `-3`, etc. Recheck for other writers.
- Start with `**Phase:** active` and a concrete Next action. After every logical
  step append to Log and overwrite Resume Point. Include unfinished changes and
  enough context for another agent to act from the checkpoint alone.
- Use stable IDs such as `S1-01` in the stage PLAN, `T001` in project TODO and
  `P001-T001` for new tasks in a named plan. Never reuse IDs. Move tasks with
  their IDs intact. Check prerequisites before starting and before completion.
  Mark work `[~]` when started. Use `[!]` for blocks or `[-]` for
  cancellations and include `Reason: ...` on the task. See `templates/plan.md`.
- Before `[x]`, verify the result, write `evidence/YYYY-MM-DD-<slug>.md` from
  the template, list the covered IDs in **Tasks**, index it in `evidence/README.md`
  and link it on each task. Include actual command excerpts and exit codes.
  Documentation edits always need a journal entry. Unplanned housekeeping with
  no checked task needs only that entry.
- Record architecture decisions in `adr/NNNN-<slug>.md` (highest number plus one,
  starting at 0001) and reusable findings in `notes/<topic>.md`. Use the templates,
  update the corresponding indexes and link to these records from the journal.

## 3. Session end (mandatory when work is finished or the user says goodbye)

1. Set the checkpoint phase to `closing`. Retain the Next action, session ID
   and pending writes. Record the Outcome, Open Questions and Next Steps.
2. Reconcile proof, task rows and indexes by ID. Use section 4 only for
   project stages. Named plans have independent lifecycles.
   Update the checkpoint after each step. On retry verify existing artifacts
   before adding anything. A conflicting artifact requires investigation.
3. Refresh the scope's STATE with the stage or plan ID, date and this journal's
   relative path in **Last session**. Record the next step. For a deliberate
   pause, retain the work in progress and **Next action** in STATE, mark the
   plan paused and release its owner. Preserve any paused stage's next action
   during unrelated root work. Verify links, results
   and consistency across the journal, plan, indexes, archive and snapshot.
4. **Last write:** replace the checkpoint as one edit with the three lines below,
   using the actual UTC time. If interrupted earlier, the retained `closing`
   checkpoint remains authoritative. Report which memory files changed.

```text
**Phase:** closed
**Closed:** YYYY-MM-DDTHH:MM:SSZ
Session finished, see Outcome.
```

## 4. Stage transition (archiving)

This section applies only to the root PLAN and its milestones. Leave the
project TODO and named plans intact. Resume a paused stage before advancing it.
Archiving is a transition outside the task list. Require a verified definition
of done and only completed or explicitly cancelled rows. Any open, active or
blocked task prevents the transition. When the next goal is undecided keep the
completed PLAN in place, record the wait in STATE and close the session normally.

1. Once the next goals are agreed, record the source and destination stages,
   date, proof path and archive path in the closing checkpoint. Check
   `archive/README.md` and existing files by stage number before creating anything.
2. Write and index closure evidence. Copy the completed PLAN into
   `archive/YYYY-MM-DD-stage-N.md` **once**. Rebase relative Markdown links from
   the new directory, e.g. `evidence/x.md` becomes `../evidence/x.md`. Keep
   fragments and external URLs intact. Append `templates/stage-archive.md` results.
3. Check all links from the archive and index the stage once in `archive/README.md`.
   Only then replace PLAN with the agreed next plan from `templates/plan.md`.
   Return to section 3 to publish STATE and close the journal.
4. After interruption reuse the recorded paths. If PLAN already names the next
   stage, verify the existing archive and finish updating STATE. Never archive
   the new plan under the previous stage's ID or overwrite a completed archive.

## Rules

- Use ISO dates, UTC close times and Latin kebab-case slugs. Keep STATE within
  80 lines. The 40-line AGENTS limit covers kit-owned files or the inserted
  instructions in an existing host file. Preserve unrelated project content.
- Keep Markdown only in `.memory/`. Store no secrets, tokens, personal data,
  temporary files, dumps or full logs there. Use `rg --hidden` for searches.
- Write skills, prompts, documentation and additions to `AGENTS.md` in English.
  Journal entries may use any language. Keep journal headings in English and
  preserve commands, identifiers and verbatim output.
- Keep one authoritative record per fact. STATE is a dated view. Append corrections
  to history. Only Resume Point and the status of an ADR may change in place.
  Index successor decisions. Record any exceptional removal in the journal.
- Add a memory directory or document type only with an ADR, a README map entry
  and an AGENTS update if startup changes. Split long topics into notes or ADRs.
