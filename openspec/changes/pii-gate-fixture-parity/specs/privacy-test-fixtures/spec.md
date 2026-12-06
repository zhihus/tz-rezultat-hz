# Spec Delta

## ADDED Requirements

### Requirement: Approved synthetic contact fixtures are narrowly allow-listed

The privacy gate MUST allow the exact synthetic contact values approved in
`sanitize-identifiers/design.md`: `noreply@example.invalid` and
`+7 (000) 000-00-00`. It MUST continue to report other values that match
the e-mail or phone patterns. A matching domain, country-code prefix or
numeric pattern MUST NOT grant an exemption. The regular expressions and
path-scanning rules MUST NOT be weakened.

#### Scenario: approved synthetic contacts are scanned

- **WHEN** a tracked file contains either exact approved synthetic contact
  value
- **THEN** the privacy gate accepts that value without suppressing other
  findings in the file

#### Scenario: another syntactically valid contact is introduced

- **WHEN** a tracked file contains an e-mail or phone matching the detector
  but not exactly present in its approved allow-list
- **THEN** the privacy gate reports the value and exits non-zero

### Requirement: Platform-tool tests do not embed machine-specific executable paths

The W05 platform-tools test MUST mock discovered PowerShell and WScript
executables using executable names rather than absolute host paths. It MUST
assert that the checker reports the discovered executable name. The test
MUST remain independent of the operating system where it is executed.

#### Scenario: Windows executable discovery is mocked on another host

- **WHEN** the platform-tools test simulates a Windows host and a discovered
  PowerShell or WScript executable
- **THEN** it uses only the executable name and verifies the name in output,
  without embedding a machine-specific absolute path in the tracked test
