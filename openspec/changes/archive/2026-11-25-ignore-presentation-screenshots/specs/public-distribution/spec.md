# Spec Delta

## ADDED Requirements

### Requirement: Presentation screenshot sources are ignored

The presentation's source screenshots MUST NOT be committable: the
root-anchored pattern `/скриншоты-презентации/` MUST be present in
`.gitignore`. The pattern MUST be anchored to the repository root so a
same-named folder inside the skill (e.g. under `references/`) is not
hidden by it. The folder itself MUST stay on disk — ignoring is not
deleting or moving.

#### Scenario: a screenshot source would be committed

- **WHEN** `git check-ignore` is asked about
  `скриншоты-презентации/Скриншот1.jpg`
- **THEN** the path is ignored and `git status` does not list the
  folder as untracked

#### Scenario: a same-named folder deeper in the tree

- **WHEN** a folder named `скриншоты-презентации` exists inside the
  skill (not at the repository root)
- **THEN** it is NOT ignored — the pattern is root-anchored
