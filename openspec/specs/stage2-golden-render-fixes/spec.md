# stage2-golden-render-fixes Specification

## Purpose
Define the golden Stage 2 rendering regressions: parse the renderer's output path safely and avoid adding a synthetic table-caption placeholder when the source specification contains no captioned tables.

## Requirements

### Requirement: золотой рендер не падает на языке документа и не ставит плейсхолдер при пустой подписи

The golden stage2 render checks SHALL NOT be rejected by the test harness
because of the `(язык ru-RU)` suffix in the render_md report line, and the
pipeline SHALL NOT add a `Таблица - [НОМЕР]` placeholder to a markdown table
when no table in the spec (density or variations) has `has_caption`.

#### Scenario: путь из отчёта render_md
- **WHEN** render_md.py prints `DOCX -> <path> (язык ru-RU)`
- **THEN** the test harness parses only `<path>` and checks its existence

#### Scenario: пустой список подписанных таблиц
- **WHEN** neither density.tables nor variations.tables (or all entries) has has_caption
- **THEN** render_md does not add the `Таблица - [НОМЕР]` placeholder
