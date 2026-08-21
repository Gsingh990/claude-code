# CLAUDE.md — Lens (Cloud Lifecycle Remediation)

Architecture rules for this repository. Read before writing any code.

## What Lens is

Lens discovers end-of-life / end-of-support (EOL/EOS) cloud resources **and** deep
host-level software & license inventory across AWS, Azure, and GCP, assesses and
prioritizes them, and generates **human-approved** remediations as plans and pull
requests. It is **read-only by default** and **never** makes direct production changes.

## The one law: no cloud SDK in business logic

**ONE codebase, ANY cloud.** No cloud-native SDK, service name, or resource ID may
appear in business logic (agents, scoring, orchestration, RAG, UI). This is enforced
in code review.

- Business logic imports **ports only** — the provider-neutral interfaces in
  `core/ports/`.
- Each cloud gets exactly **one adapter** under `adapters/{aws,azure,gcp,local}/`
  implementing those ports.
- Adapters are selected **at runtime** by `core/provider_factory.py`, driven by the
  `CLOUD_PROVIDER` environment variable and the capability→service maps in
  `core/providers/{cloud}.yaml`.
- If a cloud lacks a managed service for a capability, its adapter uses a **portable
  OSS fallback** (e.g. pgvector, MinIO, Valkey, Temporal). Business logic never knows
  the difference.
- All cloud/host access is exposed to agents via **MCP tools** (`mcp/`) — never
  hardcoded SDK calls inside agents.

If you find yourself typing `boto3`, `azure.`, `google.cloud`, an ARN, a resource
group, or a project ID anywhere outside `adapters/`, stop — it belongs behind a port.

## Ports (the provider-neutral contract)

`ComputeRuntime, EventBus, Queue, ObjectStore, StateStore, VectorStore, SecretStore,
IdentityProvider, ModelProvider, CostProvider, InventoryProvider, HostCollector,
AuditLog, CICDRunner`

## Read-only / write posture

- **DISCOVER** is 100% read-only: registry/WMI/CIM reads, SELECT-only queries,
  package-manager queries, `systemctl list-units`, `ss`, `netstat`, cert stores, and
  cloud describe/list APIs. NO writes, NO agents installed on targets, NO creds stored.
- **REMEDIATE** only ever emits a runbook + IaC (OpenTofu/Terraform) patch + a pull
  request. It **never executes** production changes. Approval is a human gate at every
  agent step.
- Writes (scoped, session-based) are permitted only for the REMEDIATE PR path via
  `IdentityProvider`; all access is logged via `AuditLog`; policy-as-code (OPA)
  guardrails sit behind a Guardrails port.

## Data model

The unified resource graph lives in `core/model/`. Every record carries `source`,
`collected_at`, `confidence`, and `read_only=true`. See `docs/data-model.md`.

## Coding standards

- Python 3.12, fully typed. `ruff` for lint/format, `mypy --strict` for types.
- 12-factor config; zero hardcoded secrets, account IDs, or regions.
- Idempotent, least-privilege, fail-safe (default no-op on ambiguity).
- Structured logging. Unit + integration tests ≥ 80% coverage.
- A **provider-conformance test suite** (`tests/conformance/`) runs the SAME tests
  against every adapter (including `local`) to prove portability.

## Build phases

1. **Scaffold + ports + provider factory + local adapter + deep read-only DISCOVER**
   (cloud + host + license) with WinRM/SSH collectors and entitlement importer. ← current
2. ANALYZE — dependency graph + breaking-change detection.
3. PRIORITIZE — deterministic cost × risk × blast-radius scoring, license-fused.
4. REMEDIATE — runbook + IaC patch + PR generation (never executes).
