# Lens — Cloud Lifecycle Remediation (CLR)

Cloud-agnostic platform that **discovers** end-of-life / end-of-support cloud
resources and deep host software & license inventory across AWS, Azure, and GCP,
**assesses & prioritizes** them, and generates **human-approved** remediations as
plans and pull requests.

**Read-only by default. Never makes direct production changes.**

## The one law

One codebase, any cloud. No cloud SDK, service name, or resource ID in business
logic — everything goes through ports (`core/ports/`) implemented by one adapter
per cloud (`adapters/{aws,azure,gcp,local}/`), selected at runtime by
`core/provider_factory.py` via `CLOUD_PROVIDER`. See [CLAUDE.md](./CLAUDE.md).

## Status: Phase 1 scaffold

- ✅ Repo scaffold + `CLAUDE.md` architecture rules
- ✅ Port interfaces (`core/ports/`)
- ✅ Provider factory + per-cloud capability maps (`core/providers/*.yaml`)
- ✅ `local` reference adapter (credential-free)
- ✅ Unified DISCOVER data model (`core/model/`) + [docs](./docs/data-model.md)
- ✅ Provider-conformance test skeleton (`tests/conformance/`)
- ⬜ Deep read-only DISCOVER agent, WinRM/SSH collectors, entitlement importer (next)

## Quickstart

```bash
pip install -e ".[dev]"
CLOUD_PROVIDER=local pytest        # runs the conformance suite against the local adapter
ruff check . && mypy .
```
