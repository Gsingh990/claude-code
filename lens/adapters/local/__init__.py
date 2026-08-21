"""Local / OSS-fallback adapter — the default, credential-free provider.

Implements every port with an in-process or OSS-backed stub so the full stack
runs on a laptop and the provider-conformance suite has a concrete target. This
is the reference implementation the cloud adapters must match behaviorally.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Iterable, Iterator, Optional

from core.model import (
    CloudResource,
    HostInventory,
    LicenseEntitlement,
    LifecycleStatus,
    OSInfo,
    Provenance,
    Software,
)
from core.ports import (
    AuditLog,
    CICDRunner,
    CostProvider,
    HostCollector,
    HostTarget,
    IdentityProvider,
    InventoryProvider,
    ModelProvider,
    ObjectStore,
    SecretStore,
    StateStore,
    VectorStore,
)

_NOW = lambda: datetime.now(timezone.utc)  # noqa: E731


class LocalInventory(InventoryProvider):
    def discover_resources(self) -> list[CloudResource]:
        return [
            CloudResource(
                source=Provenance.CLOUD_API,
                collected_at=_NOW(),
                confidence=1.0,
                resource_id="local-cache-1",
                kind="cache",
                engine="redis",
                version="6.0",
                region="local",
                account_ref="local",
                eol_status=LifecycleStatus.EOL,
            )
        ]

    def cost_exposure(self, resource: CloudResource) -> float:
        return resource.cost_delta


class LocalHostCollector(HostCollector):
    def collect(self, target: HostTarget) -> HostInventory:
        return HostInventory(
            source=Provenance.SSH if target.os_family == "linux" else Provenance.WINRM,
            collected_at=_NOW(),
            confidence=1.0,
            host_id=target.host_id,
            os=OSInfo(
                source=Provenance.SSH,
                collected_at=_NOW(),
                confidence=1.0,
                name="Ubuntu",
                version="18.04",
                eol_status=LifecycleStatus.EOL,
            ),
            software=(
                Software(
                    source=Provenance.SSH,
                    collected_at=_NOW(),
                    confidence=1.0,
                    name="openssl",
                    version="1.1.1",
                    package_manager="deb",
                ),
            ),
        )


class LocalCost(CostProvider):
    def monthly_cost(self, resource_ref: str) -> float:
        return 0.0


class LocalObjectStore(ObjectStore):
    def __init__(self) -> None:
        self._data: dict[str, bytes] = {}

    def put(self, key: str, data: bytes) -> None:
        self._data[key] = data

    def get(self, key: str) -> bytes:
        return self._data[key]


class LocalStateStore(StateStore):
    def __init__(self) -> None:
        self._data: dict[tuple[str, str], dict[str, Any]] = {}

    def read(self, collection: str, key: str) -> Optional[dict[str, Any]]:
        return self._data.get((collection, key))

    def write(self, collection: str, key: str, value: dict[str, Any]) -> None:
        self._data[(collection, key)] = value


class LocalVectorStore(VectorStore):
    def __init__(self) -> None:
        self._ns: dict[str, list[tuple[str, list[float], dict]]] = {}

    def upsert(self, namespace: str, vectors: Iterable[tuple[str, list[float], dict]]) -> None:
        self._ns.setdefault(namespace, []).extend(vectors)

    def query(self, namespace: str, vector: list[float], k: int) -> list[dict[str, Any]]:
        return [meta for _id, _vec, meta in self._ns.get(namespace, [])[:k]]


class LocalSecretStore(SecretStore):
    def get_secret(self, name: str) -> str:
        import os

        return os.environ.get(name, "")


class LocalIdentity(IdentityProvider):
    def assume(self, scope: str, *, write: bool = False) -> "LocalIdentity":
        return self


class LocalModel(ModelProvider):
    def complete(self, prompt: str, **kwargs: Any) -> str:
        return f"[local-echo] {prompt[:64]}"


class LocalAudit(AuditLog):
    def __init__(self) -> None:
        self.events: list[dict[str, Any]] = []

    def record(self, event: dict[str, Any]) -> None:
        self.events.append(event)


class LocalCICD(CICDRunner):
    def open_pr(self, branch: str, title: str, body: str, patch: str) -> str:
        # Local adapter writes a patch file; it never merges or executes.
        return f"local-pr://{branch}"


def build(config: Any) -> Any:
    """Factory entrypoint used by ``core.provider_factory.build_provider``."""
    from core.provider_factory import ProviderBundle

    return ProviderBundle(
        config=config,
        inventory=LocalInventory(),
        host_collector=LocalHostCollector(),
        cost=LocalCost(),
        object_store=LocalObjectStore(),
        state_store=LocalStateStore(),
        vector_store=LocalVectorStore(),
        secret_store=LocalSecretStore(),
        identity=LocalIdentity(),
        model=LocalModel(),
        audit=LocalAudit(),
        cicd=LocalCICD(),
    )
