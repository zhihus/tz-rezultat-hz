# Spec Delta

## Purpose

Define the global Preflight integration contract for every registered
application, runtime, library, skill, renderer and operating-system tool.
The Unica workflow is one consumer of this common two-phase dispatcher, not
a replacement for the rest of the environment checks.

## ADDED Requirements

### Requirement: Complete dependency inventory is preserved

The two-phase Preflight MUST partition the full existing check inventory.
Every current check MUST be mapped exactly once to Phase A, Phase B or an
explicit shared guard. The refactor MUST NOT delete, weaken, shallowly
replace, duplicate or silently make optional any existing check. New
dependencies MUST declare their phase, requiredness, platform applicability
and enabled state in the shared dependency manifest.

Phase A covers host-level prerequisites: Harness applicability, writable
work folder guard, Python/bootstrap runtime, pinned package probes, settings,
format-agent integrity, grilling, tz-1c-style and other installed-skill
integrity, Word COM/LibreOffice renderer availability and trial render,
PowerShell, WScript, and the Unica plugin/runtime/handshake/active-session
slice. Each check retains its current implementation and diagnostic depth.

Phase B covers project-scoped prerequisites: project association, canonical
project manifest, workspace/project layout, sample layout, v8project/source
set validation, Git root and policy, repository readiness, and any other
dependency whose inputs require selected project/workspace artifacts.
Unica `view` provides workspace discovery; it does not replace the other
Phase B checks.

#### Scenario: all Phase A toolchain checks remain active

- **WHEN** the host is supported and corresponding dependencies are enabled
- **THEN** every applicable Phase A check runs and contributes its structured
  result to the same final verdict, whether or not Unica succeeds

#### Scenario: all Phase B project checks run

- **WHEN** workspace discovery and project selection are complete
- **THEN** every enabled Phase B check runs, including non-Unica project,
  sample, layout and Git checks

### Requirement: Shared safety gates precede expensive checks

Argument and local manifest validation MAY run first. The Preflight MUST
then run `check_write` before any external/network/child-process/COM/renderer
or MCP probe that depends on the work folder. A failed write guard MUST
prevent those probes from starting. It MUST NOT prevent independent local
checks that are safe and do not need the work folder.

#### Scenario: missing work folder

- **WHEN** the work folder is absent or not writable
- **THEN** the write failure is reported and no dependent external probes
  are launched

### Requirement: Phase dispatch preserves semantics and status accounting

Phase membership controls only when a check executes; it MUST NOT change
its implementation, requiredness, platform semantics, severity, remediation
or output key. All results MUST feed the existing shared result registry,
formatter, user-message catalog and one final report. A future-phase row is
`DEFERRED`, not `SKIP`, `PASS` or completed. A required applicable FAIL or
INCOMPLETE blocks; optional failures remain WARN; platform mismatch is
`NOT_APPLICABLE` even for a required enabled row; required disabled is FAIL.

#### Scenario: Phase B row in Phase A

- **WHEN** Phase A encounters an enabled required Phase B dependency
- **THEN** it prints `DEFERRED`, does not dispatch it, and reports that the
  overall process is pending

### Requirement: Phase B does not rerun every Phase A check

Within a single orchestration run, Phase B MUST reuse valid Phase A results
from that run and revalidate only shared guards, volatile/session-bound
checks and checks invalidated by changed inputs. It MUST NOT rerun expensive
renderer trials, full library import probes or all skill-integrity scans
merely because Phase B started. A separately invoked Phase B MUST verify that
its Phase A result belongs to the same work folder, phase schema and current
session; otherwise it repeats only the minimum required Phase A checks.

#### Scenario: Phase A results are still valid

- **WHEN** Phase B starts in the same orchestration and no Phase A inputs
  changed
- **THEN** stable Phase A checks are not repeated

### Requirement: Unica remains a normal dependency within the global flow

Unica-specific setup may impose additional workspace sequencing after Phase A:
`unica.view {}` → v8project creation/validation → Git setup → index search and
verification → `unica.check`. This sequence MUST NOT bypass or reorder the
other Phase A and Phase B dependency checks. DESCRIPTION GATE and analysis
remain blocked until all required applicable checks across both phases and
all Unica readiness gates are complete.

#### Scenario: Unica passes but another dependency fails

- **WHEN** Unica is ready but a required renderer, library, application or
  installed-skill check fails
- **THEN** the common Preflight verdict remains blocked by that dependency