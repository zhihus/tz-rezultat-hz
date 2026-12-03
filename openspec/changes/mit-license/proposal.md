# Add an MIT license

## Why

The repository is published publicly and needs an explicit free license.
The owner chose **MIT**: it is free, permissive, and lets anyone use,
modify and redistribute the skill (including commercially) with no
obligation beyond attribution — the best fit for an analyst-facing tool
meant to be shared freely.

## What Changes

- New `LICENSE` (MIT, holder «tz-rezultat-hz contributors» — no personal
  name, to keep personal data out of the published tree).
- New `THIRD-PARTY.md`: third-party components and their licenses, with
  the distinction between **redistributed** and **pip-installed at setup
  time** (the latter are not distributed by this repository).
- `README.md`: a `## License` section (MIT + pointer to `THIRD-PARTY.md`).

## Capabilities

- `public-distribution` (MODIFIED): the published tree MUST carry a
  license and a third-party notice.

## Impact

- Adds two files and one README section; no code change.
- Note: `PyMuPDF` is AGPL and `format-agent-skill` is PolyForm
  Noncommercial — neither is redistributed by this repository, so MIT
  remains valid for the project's own code.
