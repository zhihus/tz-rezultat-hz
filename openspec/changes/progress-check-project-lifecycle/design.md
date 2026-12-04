# Design

Keep the existing eight-step progress model and progress-record format.

The artifact table becomes an explicit set of required glob groups: every listed pattern must match at least one path. Step 1 contains only settings.yaml; the project manifest is moved to Step 3 alongside projects/*/references. Business-TZ detection reads the root projects.yaml (with the existing projects/projects.yaml compatibility location).

The first live Unica call remains the final action of Step 1. The §1 description request moves to the start of Step 2, after a valid Unica result and before DESCRIPTION GATE. This removes the conflict between the prohibition on pre-warm-up questions and the old placement of the description pack.

No session readiness is added to прогресс.json; Unica readiness remains a live-session confirmation by the agent.

**Index readiness and resume.** прогресс.json stays on-disk-artifacts-only; Unica readiness is confirmed live per session (one unica.view {} + control search) and never persisted. On resume the agent runs check_progress.py FIRST, then confirms the live session + index, then continues from the reported first unfinished step; initial setup is repeated only when artifacts or the session are actually lost.
