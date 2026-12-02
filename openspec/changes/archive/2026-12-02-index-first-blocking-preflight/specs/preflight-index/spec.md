# Spec Delta

## ADDED Requirements

### Requirement: Blocking index warm-up at the start of preflight

After `find_config.py` succeeds (exit 42 stops everything), the Unica
index warm-up MUST run before any other pre-flight check (Word COM,
LibreOffice, skills, layout). It MUST wait for the index with a loop
(progress line every 30 s, `[индекс] формируется… (уже N с)`) and a
900 s deadline. On success → `[OK] "индекс готов"`. On timeout, RPC
error or `invalid_state` → `[FAIL]` with a fix path — the preflight is
NOT passed; a "scan by export" fallback is forbidden.

#### Scenario: index ready within the deadline

- **WHEN** preflight reaches the index step with a valid v8project.yaml
- **THEN** a progress loop runs and the result line is `[OK] индекс готов`

#### Scenario: index missing after the deadline

- **WHEN** 900 s pass without a `unica.search` answer
- **THEN** the result line is `[FAIL]` and the agent stops — no
  continuation, no export fallback

#### Scenario: no v8project.yaml yet

- **WHEN** the work folder has no v8project.yaml
- **THEN** the warm-up is skipped and find_config (exit 42) drives the
  flow unchanged

### Requirement: Step 1 announcement

The agent MUST print one sentence before running the index warm-up, before
any check: «Началась подготовка инструментов для создания ТЗ. Пока идёт
подготовка — можно заниматься своими делами, это займёт примерно от 5 до
15 минут. Вы увидите в чате прогресс подготовки.» After that, the agent
waits for the single blocking call and does not poll or continue until
[OK].
