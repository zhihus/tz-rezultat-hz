# Proposal: document-language-ru

## Why

The 12th version of the presentation (`презентации/final12.pptx`) came out
with English as the editing/proofing language of the text: runs created by
the builder carry `lang="en-US"` (or no language at all), so when the
analyst starts editing a slide PowerPoint tags the new Russian text as
English and the whole slide is underlined in red. The same defect appears
in any generated document: Russian text with an English language tag is
unusable for hand-editing, and the analyst cannot tell real typos from
false positives.

Second problem of the same session: every fix was applied in place, inside
the current version file, and each rebuild of the deck from its original
source (`final10.pptx`) wiped the analyst's own edits made in the newer
file. Both are working-rule gaps, not code bugs: the rules say nothing
about the language of a generated document and nothing about how a
hand-edited presentation version evolves.

## What Changes

### Part A — project rule: Russian proofing language

AGENTS.md gets a rule: every generated document (PPTX/DOCX/PDF,
presentations included) MUST carry Russian as the proofing language —
`lang="ru-RU"` on all text properties (runs, paragraph defaults, style
defaults, including `p:defaultTextStyle` of the presentation and the
master text styles). A Russian text with an English language tag is a
defect, not a cosmetic detail.

### Part B — project rule: a new version for every edit

AGENTS.md gets a rule: a presentation or a document is never edited in
place. Every change produces the next version file (`final13.pptx` from
`final12.pptx`), the previous version stays untouched. A small edit is
still a new version. The new version is derived from the current file —
never rebuilt from an earlier source — so the analyst's own edits survive.

### Part C — the artifact itself

`презентации/final13.pptx` (from `final12.pptx`): all text properties
normalised to `ru-RU` (771 attributes, 0 `en-US`), the analyst's edits
preserved verbatim.

## Impact

- `AGENTS.md` (Rules section) — two new rules.
- `openspec/specs/document-output/` — new capability spec (delta on
  archive).
- Not affected: skill scripts, `конвейер/` mirrors, tests, `.gitignore`
  (presentations stay outside the product). The presentation builder stays
  a scratch tool in `temp/`; no automated test is added because the
  artifact is not part of the product and no builder is committed.
