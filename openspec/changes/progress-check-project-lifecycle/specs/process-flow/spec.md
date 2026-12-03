# Spec Delta

## Requirement: Step artifacts follow the project lifecycle

Step 1 MUST require settings.yaml and MUST NOT require the project manifest. Step 3 MUST require both the work-folder projects.yaml manifest and at least one projects/*/references directory. Each configured artifact pattern for a step is a required group; every group MUST match at least one artifact.

### Scenario: new project has not yet been initialized

- **WHEN** Step 1 and Step 2 are complete but projects.yaml and projects/*/references do not yet exist
- **THEN** check_progress.py MUST report Step 3 as the first unfinished step, not Step 1

### Scenario: unrelated project YAML must not replace settings

- **WHEN** a YAML file exists under projects/ but settings.yaml is absent
- **THEN** check_progress.py MUST report Step 1 as unfinished

### Scenario: Step 3 is only partially initialized

- **WHEN** the project references directory exists but the root projects.yaml manifest is absent (or vice versa)
- **THEN** Step 3 MUST remain unfinished and identify the missing artifact group

## Requirement: Business document type is read from the canonical manifest

Business-TZ detection MUST read the work-folder projects.yaml manifest (and the supported projects/projects.yaml fallback), not YAML files under projects/*.

### Scenario: business document type

- **WHEN** the canonical manifest declares doc_type: бизнес-ТЗ
- **THEN** Step 6 is skipped without requiring obj-map.json or a Step 6 progress record

## Requirement: Description request follows Unica warm-up

The initial description pack (§1) MUST be asked at the start of Step 2, after the first live unica.search returns a valid result and before DESCRIPTION GATE. No user question may precede the first live Unica call.

### Scenario: description input after warm-up

- **WHEN** the first live unica.search has returned a valid result
- **THEN** the agent asks the §1 description question and then runs DESCRIPTION GATE
