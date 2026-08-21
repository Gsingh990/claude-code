"""Provider-neutral port interfaces — the contract between business logic and clouds.

Business logic imports **only** from here. Concrete implementations live in
``adapters/{aws,azure,gcp,local}/`` and are wired by ``core.provider_factory``.

No cloud SDK, service name, or resource identifier appears in this module.
DISCOVER-related ports are strictly read-only; the only write path is the
scoped, human-gated REMEDIATE PR flow via ``CICDRunner`` + ``IdentityProvider``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Iterable, Iterator, Optional

from core.model import CloudResource, HostInventory, LicenseEntitlement


# --- Infrastructure ports ----------------------------------------------------


class ComputeRuntime(ABC):
    """Runs containerized units (AgentCore / AKS / GKE, or local)."""

    @abstractmethod
    def submit(self, image: str, args: list[str]) -> str: ...


class EventBus(ABC):
    """Publish/subscribe (EventBridge / EventGrid / Eventarc, or local)."""

    @abstractmethod
    def publish(self, topic: str, event: dict[str, Any]) -> None: ...

    @abstractmethod
    def subscribe(self, topic: str) -> Iterator[dict[str, Any]]: ...


class Queue(ABC):
    """Work queue (SQS / Service Bus / Pub-Sub, or local)."""

    @abstractmethod
    def enqueue(self, name: str, payload: dict[str, Any]) -> None: ...

    @abstractmethod
    def dequeue(self, name: str) -> Optional[dict[str, Any]]: ...


class ObjectStore(ABC):
    """Blob storage (S3 / Blob / GCS, or MinIO/local)."""

    @abstractmethod
    def put(self, key: str, data: bytes) -> None: ...

    @abstractmethod
    def get(self, key: str) -> bytes: ...


class StateStore(ABC):
    """Key/document state (DynamoDB / CosmosDB / Firestore, or local)."""

    @abstractmethod
    def read(self, collection: str, key: str) -> Optional[dict[str, Any]]: ...

    @abstractmethod
    def write(self, collection: str, key: str, value: dict[str, Any]) -> None: ...


class VectorStore(ABC):
    """Vector search for RAG (OpenSearch / AI Search / Vertex, or pgvector)."""

    @abstractmethod
    def upsert(self, namespace: str, vectors: Iterable[tuple[str, list[float], dict]]) -> None: ...

    @abstractmethod
    def query(self, namespace: str, vector: list[float], k: int) -> list[dict[str, Any]]: ...


class SecretStore(ABC):
    """Session-scoped secrets (Secrets Manager / Key Vault / Secret Manager).

    No persistent creds are stored by Lens; access is session-based and audited.
    """

    @abstractmethod
    def get_secret(self, name: str) -> str: ...


class IdentityProvider(ABC):
    """Scoped identity/assume-role. Read-only default; scoped write for REMEDIATE."""

    @abstractmethod
    def assume(self, scope: str, *, write: bool = False) -> "IdentityProvider": ...


class ModelProvider(ABC):
    """LLM access (Bedrock / Azure OpenAI / Vertex). Provider-agnostic."""

    @abstractmethod
    def complete(self, prompt: str, **kwargs: Any) -> str: ...


class AuditLog(ABC):
    """Append-only audit trail. Every access in Lens is recorded here."""

    @abstractmethod
    def record(self, event: dict[str, Any]) -> None: ...


class CICDRunner(ABC):
    """CI/CD + PR creation (GitHub Actions / GitLab / Cloud Build).

    ``open_pr`` CREATES a pull request only — it never merges or executes changes.
    """

    @abstractmethod
    def open_pr(self, branch: str, title: str, body: str, patch: str) -> str: ...


# --- DISCOVER ports (strictly read-only) -------------------------------------


class InventoryProvider(ABC):
    """Read-only discovery of cloud resources, normalized to the resource graph."""

    @abstractmethod
    def discover_resources(self) -> list[CloudResource]: ...

    @abstractmethod
    def cost_exposure(self, resource: CloudResource) -> float: ...


@dataclass(frozen=True, slots=True)
class HostTarget:
    """A host to inventory. Credentials are resolved per-session via SecretStore,
    never stored on the target or in this object."""

    host_id: str
    address: str
    os_family: str  # "windows" | "linux"


class HostCollector(ABC):
    """Agentless, read-only deep host inventory (WinRM for Windows, SSH for Linux).

    NO writes, NO agents installed, NO creds stored. Uses the agentless
    SQL-toolkit pattern: registry/WMI/CIM reads, SELECT-only queries,
    package-manager queries, ``systemctl list-units``, ``ss``/``netstat``,
    cert stores.
    """

    @abstractmethod
    def collect(self, target: HostTarget) -> HostInventory: ...


class CostProvider(ABC):
    """Read-only cost/exposure signals for prioritization."""

    @abstractmethod
    def monthly_cost(self, resource_ref: str) -> float: ...


class EntitlementImporter(ABC):
    """Imports an entitlement source (CSV / CMDB / ITAM) into the License Ledger."""

    @abstractmethod
    def import_entitlements(self, uri: str) -> list[LicenseEntitlement]: ...
