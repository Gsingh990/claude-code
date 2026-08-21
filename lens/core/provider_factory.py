"""Provider factory — selects the adapter set at runtime.

Reads ``CLOUD_PROVIDER`` (aws|azure|gcp|local), loads the matching
``core/providers/<cloud>.yaml`` capability→service map, and returns a
``ProviderBundle`` wiring every port to that cloud's adapter. Business logic
depends only on the returned ports, never on which cloud was chosen.
"""

from __future__ import annotations

import importlib
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

VALID_PROVIDERS = ("aws", "azure", "gcp", "local")
_PROVIDERS_DIR = Path(__file__).parent / "providers"


@dataclass(frozen=True, slots=True)
class ProviderConfig:
    """Parsed capability→service map for one cloud."""

    name: str
    capabilities: dict[str, str]


def load_config(provider: str) -> ProviderConfig:
    if provider not in VALID_PROVIDERS:
        raise ValueError(
            f"Unknown CLOUD_PROVIDER={provider!r}; expected one of {VALID_PROVIDERS}"
        )
    path = _PROVIDERS_DIR / f"{provider}.yaml"
    data: dict[str, Any] = yaml.safe_load(path.read_text())
    return ProviderConfig(name=provider, capabilities=dict(data.get("capabilities", {})))


def _adapter_module(provider: str) -> Any:
    """Import the adapter package for a provider (adapters.<provider>)."""
    return importlib.import_module(f"adapters.{provider}")


@dataclass(frozen=True, slots=True)
class ProviderBundle:
    """The concrete adapter instances wired for the selected cloud.

    Attributes are typed as the port ABCs; construction is delegated to each
    adapter's ``build(config)`` factory so this module stays SDK-free.
    """

    config: ProviderConfig
    inventory: Any        # ports.InventoryProvider
    host_collector: Any   # ports.HostCollector
    cost: Any             # ports.CostProvider
    object_store: Any     # ports.ObjectStore
    state_store: Any      # ports.StateStore
    vector_store: Any     # ports.VectorStore
    secret_store: Any     # ports.SecretStore
    identity: Any         # ports.IdentityProvider
    model: Any            # ports.ModelProvider
    audit: Any            # ports.AuditLog
    cicd: Any             # ports.CICDRunner


def build_provider(provider: str | None = None) -> ProviderBundle:
    """Build the provider bundle for ``provider`` (or ``$CLOUD_PROVIDER``, default local)."""
    provider = provider or os.environ.get("CLOUD_PROVIDER", "local")
    config = load_config(provider)
    adapter = _adapter_module(provider)
    return adapter.build(config)  # each adapter package exposes build(config) -> ProviderBundle
