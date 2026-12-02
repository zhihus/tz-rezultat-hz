# Project Rules

## Project

Name: **tz-rezultat-hz**.

A skill for 1С analysts: a data-driven pipeline that turns Word samples of
1С specification documents (ТЗ) into an empty **but dense** DOCX template
(stage 1), which a filling AI agent then completes **in one pass** (stage 2
— the "retouch description → TZ" scenario, described in `llms.txt`,
Process).

Note: generated documents are Russian; context files are English.

## Context

- Directory map — `llms.txt`, Directories.
- Product — the skill `.zcode/skills/tz-rezultat-hz/` (SKILL.md,
  `scripts/`, `references/`, `bundle/`).
- `конвейер/` — a flat mirror of the skill's `scripts/` for the quick
  start; keep it in sync (see Rules).
- Document model and parsing method —
  `.zcode/skills/tz-rezultat-hz/references/` (`document-model.ru.md` +
  `.yaml`); writer mini-profiles — `references/writer-profiles.ru.md`.
- Zero-install runtime — `portable/` (downloaded by
  `portable/setup_portable.bat|sh`, not committed).
- Manifest/OpenSpec/Todoing connection (local, dev-only) —
  `.manifest/connected-agent.ru.md`: when to create specs/tasks, the
  one-change-one-task link, authority, lifecycle, recovery. Normative source —
  Manifest branch `feature/stage-1-normative-baseline`.

## Files

* Project map for the model — `llms.txt`, read first; forbidden zones —
  `.llmignore`.
* TZ production route — skill `tz-rezultat-hz`
  (`.zcode/skills/tz-rezultat-hz/`), triggers automatically.
* Do not modify pipeline scripts or project files outside the current task.
* `temp/` — scratch space (ignored); significant artifacts are **not**
  stored there.

## Rules

Universal:
* ⚠ OPENSPEC IS MANDATORY — for EVERY change in this development project
  (skill files, scripts, docs, pipeline), always and without exceptions:
  first an OpenSpec change (`openspec/changes/<name>/` — proposal.md →
  specs delta → design.md → tasks.md), validated; then implementation task
  by task; then archive. Direct unSpec'd edits are FORBIDDEN, even if the
  change looks trivial.
* ⚠ CONNECTED-AGENT CONTEXT — when `.manifest/manifest.yaml` is present,
  read `.manifest/connected-agent.ru.md` at startup: it defines the
  OpenSpec ↔ Todoing link (one change = one task), authority, lifecycle
  (`backlog → ready` only on explicit user approval), Review and recovery.
  It is local/dev-only and not published.
* ⚠ SKILL MIRRORS — after ANY change to skill files the mirrors MUST be
  updated in the same commit: the flat `конвейер/` copy and the installed
  skill (`~/.agents/skills/tz-rezultat-hz/`), including new/moved/deleted
  files and folders, not only edited ones. Then run
  `scripts/sync_check.py` — it MUST print «чисто».
* Do not delete project files — only move them to `temp/`.
* Do not modify model/server settings or global agent configurations.
* ⚠ PROJECT BOUNDARIES — each project is an independent product; never develop
  one to meet another's needs without a separate user decision. Local
  development is unrestricted, but GitHub gets ONLY the distilled product
  (code, docs, resources directly required for its use) — never personal or
  customer data, local paths, secrets, user configs, temp files, internal
  reports, or foreign materials. A file of unclear public status stays local
  until the user decides. Full policy —
  `docs/development-and-publication-policy.md`.
* ⚠ READ BEFORE PUBLIC RELEASES — read `docs/project-boundaries-and-publication.md`
  before preparing or changing public releases. Do not adapt this project to
  another project's internal needs.
* ⚠ PUBLISHING — read `PUBLISHING.md` (project root) BEFORE any publishing,
  export, GitHub sync, or change to the public skill copy. The dev
  repository is NEVER published directly; the public copy lives in
  `tz-rezultat-hz-export` (GitHub `zhihus/tz-rezultat-hz`,
  branch `main`); publishing runs ONLY through the approved export
  procedure.

Project-specific (details — in the skill and documentation):
* Template constraints and the acceptance gate — skill `tz-rezultat-hz`,
  method — `references/document-model.ru.md` §7–8.
* ⚠ TZ FILE NAME — only per the pattern derived from the samples
  (`spec.meta.file_name_pattern`, e.g. business «Заказчик_ТЗ_{КОД}_V{ВЕРСИЯ}»,
  technical «Приложение к ТЗ {КОД}_V{ВЕРСИЯ}»). The agent NEVER invents
  names — neither from the code nor "by meaning". The word «финал» is
  NEVER included: only the user adds it manually after several iterations.
* Canonical pipeline scripts — skill `scripts/`; `конвейер/` is a MIRROR:
  change a script = canon + mirror in the same commit, verify with
  `scripts/sync_check.py`.

Artifacts (presentations and any document the agent writes for the user):
* ⚠ RUSSIAN PROOFING LANGUAGE — every generated document (PPTX, DOCX, PDF,
  spreadsheet) MUST carry Russian as the proofing/editing language:
  `lang="ru-RU"` on all text properties (runs, end-of-paragraph, style
  defaults, the presentation default text style and the master text
  styles). Russian text tagged with another language is a defect: the
  editor underlines it as misspelled and the user sees red while editing.
  A document is not finished until its language census shows no non-Russian
  tags.
* ⚠ NEW VERSION PER EDIT — a presentation or a document is NEVER edited in
  place. Every change — however small — produces the next version file
  (`final13.pptx` from `final12.pptx`); the previous version stays
  untouched. The new version is derived from the CURRENT file, never
  rebuilt from an earlier source, so the edits the user has already made
  in it survive; the diff against it must contain only the agreed changes.

## Git

# ⚠️ A COMMIT IS MANDATORY FOR ANY CHANGE. ALWAYS. ALWAYS-ALWAYS. ⚠️

* Any project change — code, skills, documentation — is **committed
  immediately** per `commit-rules.md`. No "I'll do it later": the workflow
  always ends with a commit.
* One logical step = one commit (see `commit-rules.md`).
* Message format: `<type>(<scope>): <subject>` — see `commit-rules.md`.

## Git workflow (develop-first)

* `develop` is the active development baseline both locally and on GitHub.
  Keep `main` unchanged as the existing baseline/release branch.
* For each independent specification, feature, bug fix, or other change,
  create a dedicated working branch from the latest `develop` (e.g.
  `spec/<name>`, `feature/<name>`, `fix/<name>`). Do not develop new work
  directly on `main`.
* When a working branch is complete, reviewed and validated, merge it back
  into `develop` **through a pull request** — never automatically into
  `main`. Keep local and remote branch histories aligned; push working
  branches to GitHub when remote review or backup is needed.
* A transfer `develop` → `main` is a separate **release** action and requires
  the user's explicit request and approval. The dev repository is NEVER
  published directly — publication runs only through the export procedure
  (see `PUBLISHING.md`).
* Local customer-specific or developer-only supporting files must remain
  local unless demonstrably part of the public product. Never publish
  customer documents, real identifiers, personal data, local paths, secrets,
  temporary files, reports or unrelated materials.

## Testing

* TEST FIRST: every fix or new rule starts with a FAILING test that
  reproduces the defect (negative case first, then positive), then the
  fix — the test turns green. Applies to pipeline scripts, gates and
  lint rules; an element change also runs the full suite.
* Coverage rule: every pipeline mechanism (render_md flags, lint G-rules,
  final_gate F-rules, check_map G-rules, plan_sections) gets an automated
  test — a mechanism verified only by manual runs is not protected from
  regression.
* Full suite: `portable/python/python.exe tests/run_all.py`.
