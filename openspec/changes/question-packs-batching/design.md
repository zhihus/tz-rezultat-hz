# Design: question-packs-batching

## Decisions

### D1: Packs are enforced by SKILL.md wording + contract tests, not a new gate script
The three pack gates (content / samples / map) already exist at process
level in the process-flow change (content pack gate, samples pack gate,
map pack gate). This change does NOT add a fourth gate script.
Enforcement is:
- **SKILL.md wording** — the only file the model reads in full at start;
  Steps 2/5/6 carry the pack rule, the restate rule, the megapack
  composition, and the new-object-names exception.
- **Contract tests** — assert the SKILL.md wording is present (three fixed points, no interleaving, Self-Grill exempt from fixed-pack timing, one tool invocation = one Self-Grill round, multiple questions per round allowed, bounded answer-consistency clarification exception; «вопросов больше нет»
  precedes «Могу ли я начинать?»; ПДн business-only).
- **Existing machinery** — `check_questions.py` (question gate before
  the §6 gate) and `final_gate` already fire at the right points; the
  pack rule rides on them.

Rationale: a new script would duplicate the process-flow gates and add a
maintenance burden (mirrors, sync_check) for zero new semantics.

### D2: Depth check lives in check_questions.py as a non-blocking WARNING
The absence-claim depth check (requirement 3) is added to the existing
`check_questions.py`, NOT a new script. It MUST be a non-blocking
[ПРЕДУПРЕЖДЕНИЕ] printed in the summary, NOT a blocking FAIL.

Rationale: a blocking FAIL would contradict the existing
«no-config → ПРЕДУПРЕЖДЕНИЕ» philosophy (the gate already treats a
missing `--config` as a warning, not a fail, so a business project
without a config link is not blocked). A shallow «не найдено в
конфигурации» answer is a quality signal, not a hard violation — the
gate flags it for the agent to deepen the research, but does not block
the §6 gate.

### D3: Restate-the-answer is procedure-level, enforced by contract-test wording
The restate rule (requirement 2) is a procedure-level rule: the agent
restates each answer in its own words grounded in configuration terms
(CLAMBER answer-in-context). It is NOT scriptable — no script can verify
that a restatement is grounded. Enforcement is:
- **SKILL.md wording** — the restate rule is stated after each pack.
- **Contract test** — asserts the restate wording is present in
  SKILL.md.

Rationale: the rule is about the agent's reasoning, not about a file on
disk. The only enforceable artifact is the SKILL.md wording that the
model reads in full.

### D4: Only the two relocated prompts leave the verbatim megapack
The Step 2 §2 question pack remains the authoritative source for its
wording and options, but it no longer owns the PII-mode or unresolved
new-TZ code prompts. Those two prompts are relocated into the production
Step 3 samples pack, after sample/project confirmation and before Step 4
extraction. No other prompt wording, order or options may change.
The business-ТЗ PII choice maps to sanitize/keep; technical-ТЗ skips the
question and explicitly records the default `sanitize`. A document code
from a sample filename is a reference-sample identifier only, never the
target document code.

### D5: Answer-consistency questions are a narrow exception, not a fourth pack

After the content megapack and required supplementary research (Step 2 п.3а),
but before §6, the consistency check MAY issue one question per unresolved
contradictory fact. It MUST stop work until the user answers. This exception
is limited to contradictions between recorded answers, the task description,
configuration evidence or research; it does not permit unrelated questions,
routine discovery or arbitrary interleaving. Self-Grill remains its separate dialogue exception, with one invocation per round and multiple related questions permitted inside that round. The verbatim question-pack source file is unchanged.

## Non-goals
- No new gate script (D1).
- Edit `references/question-packs.ru.md` only to relocate the PII and unresolved target-code prompts from §2 to the Step3 samples pack; preserve all other wording/options verbatim (D4).
- No change to process-flow gate semantics (referenced, not duplicated).
- No blocking FAIL for the depth check (D2).

## Verification
- `openspec validate question-packs-batching --strict` passes.
- Red tests first for the depth check (absence claim without cfe/caller
  mention → WARNING line; with mention → clean).
- Contract tests assert SKILL.md wording (packs rule, Self-Grill one-invocation/one-round semantics with multiple questions permitted per round, restate,
  megapack-by-type, new-object-names, «вопросов больше нет» before
  «Могу ли я начинать?»).
- `scripts/sync_check.py` prints «чисто» after mirroring.
- Full test suite green.