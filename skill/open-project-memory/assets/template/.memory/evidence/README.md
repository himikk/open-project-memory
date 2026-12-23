# Completion evidence

Why: a task is closed as `[x]` only with evidence — what exactly was checked and how.
This makes the plan verifiable when the executor changes (another agent, a human,
another model).

Template: `../templates/evidence.md`. File: `YYYY-MM-DD-<task-slug>.md`.

## When to create

Every checked task needs evidence. Include its stable ID in the comma-separated
**Tasks** field and link the indexed file on that task. One verification run may
cover several IDs. Start the Verdict with `Done` only when verification passed.
Stage closure always needs indexed evidence, linked from the archive results.
Documentation edits outside checked tasks need only a journal entry.

## Rules

- Excerpts only: key output lines (10–20), exit codes, commit hashes.
  Full logs and artifacts stay outside the repository.
- Never include secrets, tokens or personal data (see "Rules" in `.memory/PROTOCOL.md`).
- Rebase task links when archiving a plan under `archive/`.

## Index

| Evidence | Task / stage | Date |
|----------|--------------|------|
| _none yet_ | | |
