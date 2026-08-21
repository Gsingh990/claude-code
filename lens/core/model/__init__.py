"""Lens unified resource-graph data model (DISCOVER output).

Every record is read-only and carries provenance: ``source``, ``collected_at``,
``confidence``. Nothing here imports a cloud SDK — these are provider-neutral
value objects populated by adapters and consumed by business logic.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class Provenance(str, Enum):
    """Where a record was collected from."""

    CLOUD_API = "cloud_api"
    WINRM = "winrm"
    SSH = "ssh"
    ENTITLEMENT_IMPORT = "entitlement_import"
    LICENSE_RULES = "license_rules"


@dataclass(frozen=True, slots=True)
class Record:
    """Base for every discovered record. Immutable; always read-only."""

    source: Provenance
    collected_at: datetime
    confidence: float  # 0.0-1.0
    read_only: bool = True


class LifecycleStatus(str, Enum):
    SUPPORTED = "supported"
    EOS_APPROACHING = "eos_approaching"  # end-of-support approaching
    EOS = "eos"
    EOL = "eol"
    UNKNOWN = "unknown"


class LicenseState(str, Enum):
    LICENSED = "licensed"
    UNLICENSED = "unlicensed"
    OVER_DEPLOYED = "over_deployed"
    UNDER_UTILIZED = "under_utilized"
    UNKNOWN = "unknown"


# --- Cloud-resource inventory (per resource) ---------------------------------


@dataclass(frozen=True, slots=True)
class CloudResource(Record):
    """A single cloud resource, normalized across providers.

    ``kind`` is a provider-neutral capability label (e.g. "cache", "object_store"),
    never a cloud service name. Adapters map native services onto it.
    """

    resource_id: str = ""          # opaque, provider-scoped; never parsed by logic
    kind: str = ""                 # provider-neutral capability label
    engine: str = ""               # e.g. "redis", "postgres"
    version: str = ""
    region: str = ""
    account_ref: str = ""          # subscription/project/account, opaque
    eol_status: LifecycleStatus = LifecycleStatus.UNKNOWN
    eol_date: Optional[datetime] = None
    cost_delta: float = 0.0
    owner_tags: dict[str, str] = field(default_factory=dict)


# --- Host / machine deep inventory (per VM / server / node) ------------------


@dataclass(frozen=True, slots=True)
class Software(Record):
    name: str = ""
    publisher: str = ""
    version: str = ""
    install_date: Optional[datetime] = None
    install_path: str = ""
    architecture: str = ""
    package_manager: str = ""      # deb/rpm/msi/store
    eol_status: LifecycleStatus = LifecycleStatus.UNKNOWN


@dataclass(frozen=True, slots=True)
class RunningService(Record):
    name: str = ""
    display_name: str = ""
    state: str = ""
    start_type: str = ""
    run_as: str = ""
    listening_ports: tuple[int, ...] = ()


@dataclass(frozen=True, slots=True)
class OSInfo(Record):
    name: str = ""
    edition: str = ""
    version: str = ""
    build: str = ""
    kernel: str = ""
    patch_level: str = ""
    eol_status: LifecycleStatus = LifecycleStatus.UNKNOWN
    eol_date: Optional[datetime] = None


@dataclass(frozen=True, slots=True)
class HostInventory(Record):
    """Deep inventory for one host (VM/server/node)."""

    host_id: str = ""
    os: Optional[OSInfo] = None
    software: tuple[Software, ...] = ()
    services: tuple[RunningService, ...] = ()
    # Certificates, endpoints, users, and network facts are added in later phases.


# --- License view (derived from inventory + LicenseRules) --------------------


@dataclass(frozen=True, slots=True)
class Product(Record):
    name: str = ""
    publisher: str = ""


@dataclass(frozen=True, slots=True)
class LicenseEntitlement(Record):
    product_name: str = ""
    metric: str = ""               # per-core, per-socket, CAL, subscription, named user
    entitled_quantity: float = 0.0
    source_ref: str = ""           # CSV/CMDB/ITAM row reference


@dataclass(frozen=True, slots=True)
class LicenseLedgerEntry(Record):
    """One row of the License Ledger, keyed by (host, product, version)."""

    host_id: str = ""
    product_name: str = ""
    version: str = ""
    consumed: float = 0.0
    entitled: float = 0.0
    state: LicenseState = LicenseState.UNKNOWN
    licensing_model: str = ""      # per-core / per-socket / CAL / subscription / BYOL / OSS
    eol_status: LifecycleStatus = LifecycleStatus.UNKNOWN
