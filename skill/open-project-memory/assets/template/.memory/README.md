# Project memory (`.memory/`)

A tool-independent system for tracking state, plans, decisions and logs.
The agent workflow is `PROTOCOL.md`, reached from the root `AGENTS.md`; this file
covers the layout and conventions.

The directory is dot-prefixed on purpose: memory is project internals, not product
documentation. Tools that skip hidden paths need `--hidden` — see
`notes/search-hidden-directories.md`.

```
.memory/
├── README.md          ← this file
├── PROTOCOL.md        ← agent workflow: init, progress, session end, archiving
├── STATE.md           ← "where we are now" snapshot (overwritten)
├── PLAN.md            ← active plan for the current stage
├── TODO.md            ← project tasks outside a plan
├── plans/
│   ├── README.md      ← named plan registry
│   └── P001-auth/     ← example with PLAN, TODO, STATE, journal/ and evidence/
├── adr/               ← architecture decisions
│   ├── README.md      ← ADR index
│   └── NNNN-<slug>.md
├── journal/           ← session log, one file per session
│   └── YYYY-MM-DD-<slug>.md
├── notes/             ← technical notes by topic
│   ├── README.md      ← notes index
│   └── <topic>.md
├── evidence/          ← proof of task completion
│   ├── README.md      ← rules and index
│   └── YYYY-MM-DD-<task-slug>.md
├── archive/           ← completed stages
│   ├── README.md      ← stage index
│   └── YYYY-MM-DD-<stage-slug>.md
└── templates/         ← stage, named-plan/, session, adr, note, evidence, stage-archive
```

## Memory layers

| Layer     | Question it answers                | Lifecycle                          | Read at startup     |
|-----------|------------------------------------|------------------------------------|---------------------|
| STATE | What was last published? | Dated view, up to 80 lines | Always |
| PLAN | Which tasks are pending? | Authoritative for this stage | Goal and open tasks |
| TODO | What else needs doing? | One row per task in its owning list | Relevant tasks |
| plans | Which goals can we switch to? | Independent plans and checkpoints | Registry and selected plan |
| ADR | Why this decision? | Append decisions, update status | Relevant index rows |
| journal | What happened? | One log per writing session | Latest outcome via STATE |
| Resume Point | Where to resume? | Updated until closed | Check phases, read unfinished checkpoints |
| notes | How does this work? | Editable | On demand |
| evidence | How was a result verified? | Append-only | On demand |
| archive | Which stages finished? | One snapshot per stage | On demand |

Follow `PROTOCOL.md` for recovery and closure. Read only the sections needed
for the current task. Active or closing checkpoints take precedence over STATE.
Keep one writer per worktree. A read-only inspection creates no records.

See [working with plans](notes/working-with-plans.md) for pause and recovery,
task moves, dependencies, progress reports and parallel work in separate trees.

## Task statuses in PLAN.md and TODO.md

- `[ ]` — not started
- `[~]` — in progress
- `[x]` — verified with linked and indexed proof
- `[-]` — cancelled (include `Reason: ...`)
- `[!]` — blocked (include `Reason: ...`)

## ADR statuses

`Proposed` → `Accepted` → (`Deprecated` | `Superseded by NNNN`).
An accepted ADR is never rewritten; on reconsideration a new ADR is created and only
the status field of the old one changes.

## Language

Use English for skills, prompts, additions to `AGENTS.md` and documentation,
including plans, ADRs, notes and evidence. Journal entries may use any language.
Keep journal section headings in English for session recovery.
