# Spec Delta

## ADDED Requirements

### Requirement: Question packs at three fixed points

Questions to the user MUST be issued ONLY in packs at three fixed
points BEFORE any creation: the content pack (before the §6 gate), the
samples pack (Step 5, before the first template build), and the map
pack (after check_map violations). One-at-a-time interleaving with
other work is FORBIDDEN; Self-Grill rounds (§2 п.0) are EXEMPT. Gate
semantics are defined by the process-flow requirements; this
requirement adds SKILL.md wording and contract-test enforcement.

#### Scenario: content pack before the §6 gate
- **WHEN** the agent is about to pass the §6 gate
- **THEN** all ledger questions have been issued consecutively in one
  pack and «вопросов больше нет» precedes «Могу ли я начинать?»

#### Scenario: samples pack before the first template build
- **WHEN** the agent is about to build the template for the first
  time (Step 5)
- **THEN** the samples pack has been issued and answered before the
  build

#### Scenario: map pack after check_map violations
- **WHEN** check_map finds violations
- **THEN** all questions from all violations are issued in one batch
  (map pack), then one re-run

#### Scenario: one-at-a-time interleaving
- **WHEN** the agent issues a single question between other work
  (scans, research, map fixes)
- **THEN** this is FORBIDDEN — the question belongs to the next pack
  at its fixed point

#### Scenario: Self-Grill rounds
- **WHEN** the agent runs Self-Grill (§2 п.0)
- **THEN** its dialog rounds are EXEMPT from the pack rule (exempt by
  design)

### Requirement: Restate-the-answer after each pack

After each answered pack the agent MUST restate every answer in its
own words grounded in configuration terms (CLAMBER answer-in-context);
if it cannot restate an answer concretely → the answer is insufficient
→ a follow-up question is asked (Rule 6: work is STOPPED until the
answer). Self-Grill rounds stay as-is (dialog rounds are exempt).

#### Scenario: an answer cannot be restated
- **WHEN** after an answered pack the agent cannot restate an answer
  concretely in configuration terms
- **THEN** the answer is insufficient → a follow-up question is
  asked; work is stopped until the answer (Rule 6)

#### Scenario: answers restated
- **WHEN** after an answered pack the agent restates every answer in
  its own words grounded in configuration terms
- **THEN** the pack is considered understood; the process continues

### Requirement: Absence-claim depth check in check_questions

`check_questions.py` MUST check the depth of absence claims: for a
USER-ONLY/DIVERGENT question whose recorded answer claims «не найдено
в конфигурации» (or a similar absence claim), the answer MUST cite
evidence depth — mention of the extension (cfe) OR caller-based
search (ОткрытьФорму / обработчики). An absence claim without depth
MUST produce [ПРЕДУПРЕЖДЕНИЕ] «ответ поверхностный — дожать
исследование» — non-blocking, printed in the summary (exit code stays
0).

#### Scenario: absence claim without depth
- **WHEN** a USER-ONLY/DIVERGENT answer claims «не найдено в
  конфигурации» without mentioning the extension (cfe) or
  caller-based search (ОткрытьФорму / обработчики)
- **THEN** [ПРЕДУПРЕЖДЕНИЕ] «ответ поверхностный — дожать
  исследование» is printed in the summary; the gate is NOT blocked

#### Scenario: absence claim with depth
- **WHEN** a USER-ONLY/DIVERGENT answer claims absence and mentions
  the extension (cfe) or caller-based search (ОткрытьФорму /
  обработчики)
- **THEN** no warning; the answer is accepted

### Requirement: Megapack composition by doc_type

SKILL.md Step 2 п.3 MUST state the megapack composition by document
type: the document type is chosen FIRST within the megapack; the ПДн
question (§2 п.2) is asked ONLY for business-ТЗ; for техническое ТЗ
it is skipped. The verbatim pack text already says the ПДн question
is NOT asked for tech-ТЗ — enforcement moves to the call-site wording
+ contract test; the verbatim pack text itself is NOT edited.

#### Scenario: business-ТЗ megapack
- **WHEN** the document type is business-ТЗ
- **THEN** the megapack includes the ПДн question (§2 п.2) after the
  document-type question (type chosen FIRST)

#### Scenario: техническое ТЗ megapack
- **WHEN** the document type is техническое ТЗ
- **THEN** the ПДн question is skipped (not asked); the megapack
  starts with the document-type question

### Requirement: New-object-names exception

Names/titles of NEW interface objects (button, command, role name)
are USER-ONLY questions of the CONTENT pack, asked BEFORE the §6 gate
(structure, not content). SKILL.md Step 2 MUST state this exception;
such names are never invented in Step 7 (evidence: live run invented
a button name from a section title).

#### Scenario: new interface object name
- **WHEN** the ТЗ introduces a NEW interface object (button, command,
  role) whose name/title is not in the configuration
- **THEN** the name is a USER-ONLY question of the CONTENT pack,
  asked BEFORE the §6 gate — never invented in Step 7

#### Scenario: Step 7 invents a name
- **WHEN** Step 7 text contains a NEW interface object name that was
  not asked in the content pack
- **THEN** this is a violation — the name must come from the
  content-pack answer, not from invention