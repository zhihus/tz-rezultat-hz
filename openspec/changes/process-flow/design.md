# Design

## Decisions
1. **`прогресс.json` over a `.md` state file.** Progress is machine
   state, not prose: script-only writes, no manual edits, append-only
   records `{step, verdict, artifacts[]}`. A markdown state file would
   invite hand edits and would need parsing to be machine-readable. The
   human-readable view is the stdout of `check_progress.py` (Russian,
   "what is done + first unfinished step + missing entry condition"),
   not a separate file — one source of truth, two projections.
2. **`check_progress.py` encodes the step DAG, it does not parse
   SKILL.md.** Each step's entry artifacts (what must exist on disk
   before it may start) are a fixed, script-owned table inside
   `check_progress.py` — the step DAG. Parsing SKILL.md prose for entry
   conditions is brittle and defeats the "script owns the mechanism"
   split (Rule 2): the script is the single source of truth for "what
   must exist", `process.md` is the human/agent-readable narration of
   the same DAG, and a contract test keeps the two aligned.
3. **Question packs formalized as gates.** The content pack already has
   a script gate (`check_questions.py` for the ledger
   `вопросы_ответы_<КОД>.md`). The samples pack and the map pack are
   procedure-level (they gate the agent's dialog, not a file), so they
   are enforced by contract tests (order, PII-before-build, batch
   semantics) plus the `final_gate` ↔ progress cross-check, not by a
   new script. This matches the existing split: classification stays
   agentic (dialog), verification is script.
4. **Two-file mirror: agent EN canonical, user RU mirror, one-commit
   sync.** `references/process.md` is the canonical, machine-adjacent
   description (English narration, per-step entry/exit/gates/packs) and
   lives with the skill. `docs/process-ru.md` is the user-facing mirror
   (short plain Russian: what happens, what the user sees, what the
   user must do, which gates fire — no script internals/paths) and
   lives in the dev project's `docs/`. A change to a step MUST change
   both files in one commit; a contract test asserts step
   numbers/titles match, so the mirror cannot drift (the mirror
   discipline already proven by `конвейер/` and `~/.agents`).
5. **`final_gate` cross-checks claimed-done steps against
   `прогресс.json`.** A step the agent claims done but that has no
   progress record is a FAIL — this closes the "agent says it's done
   but the artifact is missing" gap and makes the final verdict
   depend on the machine state, not on the model's memory.
6. **Stop/resume is script-anchored, never memory-anchored.** On stop:
   finish the current atomic action, run `check_progress.py`, report
   current/next step, wait. On resume (possibly a new session, next
   day): run `check_progress.py` FIRST and continue from the reported
   first unfinished step. The agent never resumes from context memory —
   the state file is the only resume source.
7. **Index readiness is live, not persistent.** `прогресс.json` records
   on-disk artifacts only; the Unica index readiness is confirmed live by
   the agent in each session (one live `unica.view {}` + control search)
   and is never written to `прогресс.json` as a persistent record.
   Persistent artifacts and RAM-index readiness are different kinds of
   truth — the first survives restarts, the second does not.
8. **Resume does not repeat setup.** On resume (possibly a new session)
   the agent runs `check_progress.py` FIRST, then confirms the live
   session + index, then continues from the reported first unfinished
   step. Initial setup (detection, v8project.yaml, Git) is repeated only
   when the artifacts or the session are actually lost.
