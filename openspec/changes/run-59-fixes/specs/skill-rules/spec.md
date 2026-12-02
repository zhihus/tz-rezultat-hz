# Spec Delta

## ADDED Requirements

### Requirement: Rule4↔slots↔F2 ring for unfilled oneshot slots

An unfilled oneshot slot AFTER the §6 gate MUST NOT be a guess or a
content question: the slot is formulated declaratively, and the fact
«данные не подтверждены» goes to исследование.md and the final summary.
The mark «уточнить по конфигурации» in the final DOCX is FORBIDDEN
(F2); its legal place is исследование.md and the summary. EXCEPTION: an
unfilled slot that is the NAME of a new interface object (button,
command, role) is a USER-ONLY question BEFORE the §6 gate (structure,
not content).

#### Scenario: unfilled slot after the §6 gate
- **WHEN** an oneshot slot is unfilled and the §6 gate is already passed
- **THEN** the slot is formulated declaratively, «данные не подтверждены»
  is recorded in исследование.md and the summary, and the final DOCX
  contains no «уточнить по конфигурации» mark (F2)

#### Scenario: unfilled slot is the name of a new interface object
- **WHEN** the unfilled slot is the name of a new button/command/role
- **THEN** it is a USER-ONLY question of the content pack BEFORE the §6
  gate; inventing the name is FORBIDDEN

### Requirement: Map `what` quality gate

Backend `what` MUST be a short noun phrase of at most 12 words, with no
algorithm retelling and no conditions. check_map MUST fail [G20] when
`what` is longer than 12 words or starts with «если/когда/при…».

#### Scenario: condition inside `what`
- **WHEN** backend.what = «Если сумма превышает лимит, провести…»
- **THEN** [G20] FAIL — reformulate as a noun phrase

#### Scenario: short noun phrase
- **WHEN** backend.what = «Проведение документа Заказ»
- **THEN** [G20] passes

### Requirement: Событие/Алгоритм separation (O5u)

For trigger «проведение», the line «Событие: проведение документа
<путь>.» MUST state ONLY the trigger fact; all substance lives in the
«Алгоритм» steps. Repeating a condition or algorithm inside «Событие» is
FORBIDDEN.

#### Scenario: the event line carries only the trigger
- **WHEN** the trigger is «проведение»
- **THEN** «Событие: проведение документа <путь>.» contains no conditions;
  conditions and actions live in «Алгоритм»

### Requirement: Condition hierarchy instead of flatness

Conditions MUST be LEVELS by nesting of the original condition (level 1 —
primary checks, level 2 — branches, level 3 — critical). The level MUST
be visible to the reader (numbered sub-subsections per sample 4.3.1/4.3.2
or another level marker); flat «всё на одном уровне» is FORBIDDEN. This
USER rule (analyst, run -59) takes priority over the old O8 letter: what
is banned is unreadable verbal nesting in one line, not numbered
hierarchy.

#### Scenario: conditions on one level
- **WHEN** a primary check and its branch are described in one paragraph
  without a level marker
- **THEN** violation — a numbered sub-subsection or another level marker
  is required

#### Scenario: hierarchy with a level marker
- **WHEN** a branch is formatted as sub-subsection 4.3.1 under 4.3
- **THEN** the level is visible to the reader — passes

### Requirement: New oneshot families O11 and O12

O11 «движения документов = таблица-мэппинг» (документ → регистр → вид
движения → источник данных/условие) and O12 «роль → доступная команда»
(«при добавлении роли пользователю в интерфейсе становится доступна
команда X») MUST be added to oneshots-tech.ru.md, both marked «в образцах
встречается частично (УСИЗ-15, 10); при отсутствии в образцах форма
задаётся user-ваншотом».

#### Scenario: document movements
- **WHEN** document movements are described
- **THEN** the form is a mapping table (документ → регистр → вид
  движения → источник данных/условие)

#### Scenario: role → command
- **WHEN** interface access by role is described
- **THEN** the form is «при добавлении роли пользователю в интерфейсе
  становится доступна команда X»

### Requirement: Tech-ТЗ antil dictionary

The tech-ТЗ antil dictionary MUST contain the pair «по табличной части X»
→ «по данным табличной части X» in writer-profiles.ru.md §4.2, and a
mandatory antil-dictionary section MUST be part of the miniprofile
skeleton (gen_miniprofiles).

#### Scenario: bare «по табличной части» in a draft
- **WHEN** the draft says «по табличной части Заказ»
- **THEN** the antil dictionary requires «по данным табличной части Заказ»

### Requirement: New roles section

The section «Описание новых ролей» MUST contain ONLY new roles or
changes to existing ones (extension/restriction). Standard roles MUST NOT
be described there (business-ТЗ subject).

#### Scenario: standard role in the new roles section
- **WHEN** «Описание новых ролей» describes a standard role without
  changes
- **THEN** violation — standard roles are not described there
  (business-ТЗ subject)

### Requirement: Step 5 wording on the version number

N in «версия-N» MUST be the rebuild number of the project artifacts
(«версия-1», «версия-2», …), NOT the skill version. SKILL.md Step 5 п.2
MUST replace «N = skill version» accordingly.

#### Scenario: second rebuild of the artifacts
- **WHEN** the project artifacts are rebuilt for the second time
- **THEN** the folder is «версия-2» (rebuild number, not skill version)