# Design: document-language-ru

## Decision 1 — why the language is set on every run, not only on the defaults

PowerPoint decides the language of newly typed text from the language of
the adjacent text, and falls back to the application's default editing
language when the text carries no explicit language. `final12.pptx` had
Russian inherited only from the master's `p:otherStyle` default, and the
run the analyst typed into got `lang="en-US"` — hence the red slide.

Setting `lang="ru-RU"` on every `a:rPr` / `a:endParaRPr` / `a:defRPr`
(plus `p:defaultTextStyle` in `presentation.xml` and `p:txStyles` of the
master) makes Russian the inherited language for any edit, so the analyst
never sees the defect again. Alternatives rejected: fixing only the
master default (typing still falls back to the app default) and fixing
only the analyst's run (the next slide edited has the same problem).

## Decision 2 — why the new version is patched, not rebuilt

The builder `temp/build_v12.py` regenerates the deck from `final10.pptx`
plus generated slides. Running it again after the analyst's edits would
silently drop those edits (five of them in `final12.pptx`: slide 2
«описание типов реквизитов объекта», slide 10 «— тогда вопрос
пользователю», slide 24 quote, note and row 4 wording). So the new
version is produced by a targeted patch of the current file at the XML
level: one card fill and one legend line on slide 9, plus the language
normalisation of the whole package. Everything else is copied byte for
byte, which is also what makes the analyst's edits verifiable — the text
diff between `final12.pptx` and `final13.pptx` is exactly the legend line.

## Decision 3 — no automated test

The project testing rule targets pipeline mechanisms (render flags, lint
and gate rules, scripts). A presentation is not part of the product: it is
ignored by git, and its builder is a scratch script in `temp/`. A test
would have nothing committed to test. The verification is instead a
recorded inspection of the artifact (language attribute census and a real
PowerPoint render), listed in `tasks.md`.

## Decision 4 — where the rule lives

The two rules are working rules of the project, not pipeline behaviour, so
they go to `AGENTS.md` (Rules section) rather than to the skill. The skill
keeps its own acceptance gate; if the same language defect ever shows up
in a generated DOCX, the fix belongs to the skill's document model and
needs its own OpenSpec change.
