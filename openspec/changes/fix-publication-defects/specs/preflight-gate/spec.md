# Spec Delta

## ADDED Requirements

### Requirement: Preflight network check is non-blocking

`preflight.py` MUST NOT fail the preflight when the Unica proxy is
unreachable. An unreachable proxy (TCP unreachable) MUST be reported as
`[WARN]` with wording that states it is not a blocker for the template
build; a proxy that is TCP-reachable but whose TLS cannot be verified
MUST also be `[WARN]`.

#### Scenario: the proxy is unreachable

- **WHEN** `preflight.py` cannot open a TCP connection to the configured
  proxy
- **THEN** it prints a `[WARN] Unica network` line containing «не
  блокер для сборки шаблона» and the preflight verdict is not `FAIL`
  on account of the network

#### Scenario: the proxy is reachable but TLS is unverified

- **WHEN** the proxy accepts a TCP connection but the TLS handshake
  cannot be confirmed
- **THEN** it prints a `[WARN] Unica network` line and the preflight
  verdict is not `FAIL` on account of the network
