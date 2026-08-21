"""Provider-conformance suite.

The SAME tests run against every adapter (including ``local``) to prove the
"one codebase, any cloud" law: business logic only ever sees ports, so every
provider bundle must satisfy the same behavioral contract.

Cloud adapters are added to ``PROVIDERS`` as they land (Phase 2+); they are
skipped automatically when their credentials/config are absent.
"""

from __future__ import annotations

import pytest

from core.model import CloudResource, HostInventory
from core.ports import HostTarget
from core.provider_factory import build_provider

PROVIDERS = ["local"]  # extended with "aws", "azure", "gcp" as adapters land


@pytest.fixture(params=PROVIDERS)
def bundle(request: pytest.FixtureRequest):
    return build_provider(request.param)


def test_discover_resources_are_readonly_and_provenanced(bundle) -> None:
    resources = bundle.inventory.discover_resources()
    assert isinstance(resources, list)
    for r in resources:
        assert isinstance(r, CloudResource)
        assert r.read_only is True
        assert r.source is not None
        assert 0.0 <= r.confidence <= 1.0


def test_host_collector_returns_inventory(bundle) -> None:
    inv = bundle.host_collector.collect(
        HostTarget(host_id="h1", address="127.0.0.1", os_family="linux")
    )
    assert isinstance(inv, HostInventory)
    assert inv.read_only is True
    assert inv.host_id == "h1"


def test_open_pr_creates_only(bundle) -> None:
    # CICDRunner must produce a PR reference without executing anything.
    ref = bundle.cicd.open_pr("lens/remediate-1", "title", "body", "--- patch ---")
    assert isinstance(ref, str) and ref


def test_audit_records_events(bundle) -> None:
    bundle.audit.record({"action": "discover", "provider": bundle.config.name})
