# AGENTS.md

Use `AGENTS.md` as the sole agent instruction file.
**Before any work, read `.memory/PROTOCOL.md`.** See `.memory/README.md` for the map.
Inspections and reports are read-only. Only one writer may work in a tree at a time.

Write skills, prompts, documentation and additions to `AGENTS.md` in English.
Journal entries may use any language. Keep the template's English section headings.

## Invariants (never skip)

- Check the root and all plan journals for unfinished work. On confirmed
  recovery continue the same journal. Use one dated journal per session.
- Check `.memory/TODO.md` and `.memory/plans/README.md` when present.
  Coordinate one writer per plan across worktrees. Resume paused plans on request.
- Update Resume Point after each logical step. Keep it through `closing` and mark
  the session `closed` only after verifying the plan, snapshot and indexes.
- Each `[x]` needs linked, indexed evidence. Log documentation edits in the journal.

## Project

**Purpose:** <what this project is, one line>.
**Stack:** <languages, frameworks, package manager>.
**Commands:** install `<...>` · build `<...>` · test `<...>` · lint `<...>`.

This file ships with the reference project-memory template. Fill in the fields above
at the start of the first session and replace this paragraph.
