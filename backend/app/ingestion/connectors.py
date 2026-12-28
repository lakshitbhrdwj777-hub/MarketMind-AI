"""Extensible external API data connector architecture (Phase 2 integration point).

No unauthorized scraping or live external fetches are performed here. Implement
subclasses of `ExternalDataConnector` for permitted partner/public APIs and
register them with `ConnectorRegistry`.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List


class ExternalDataConnector(ABC):
    """Contract for future permitted external product & pricing API providers."""

    connector_id: str = "base"
    display_name: str = "Base Connector"
    description: str = ""
    requires_api_key: bool = True

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True when required credentials/endpoints are present."""

    @abstractmethod
    def fetch_products(self, category: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Retrieve normalized product records from the permitted API."""

    def health_info(self) -> Dict[str, Any]:
        return {
            "connector_id": self.connector_id,
            "display_name": self.display_name,
            "description": self.description,
            "requires_api_key": self.requires_api_key,
            "status": "ready" if self.is_configured() else "awaiting_configuration",
        }


class PartnerCatalogConnectorStub(ExternalDataConnector):
    connector_id = "partner_catalog_api"
    display_name = "Permitted Partner Catalog API"
    description = "Extension point for licensed retail/manufacturer catalog APIs (scheduled for Phase 2)."

    def is_configured(self) -> bool:
        return False

    def fetch_products(self, category: str, limit: int = 50) -> List[Dict[str, Any]]:
        raise NotImplementedError(
            "External catalog API connector is a Phase 2 extension stub. Configure a licensed provider before syncing."
        )


class PublicPricingFeedConnectorStub(ExternalDataConnector):
    connector_id = "public_pricing_feed"
    display_name = "Public Pricing Observation Feed"
    description = "Extension point for authorized price observation APIs that append historical prices."

    def is_configured(self) -> bool:
        return False

    def fetch_products(self, category: str, limit: int = 50) -> List[Dict[str, Any]]:
        raise NotImplementedError(
            "Public pricing feed connector is a Phase 2 extension stub."
        )


class ConnectorRegistry:
    def __init__(self) -> None:
        self._connectors: Dict[str, ExternalDataConnector] = {}

    def register(self, connector: ExternalDataConnector) -> None:
        self._connectors[connector.connector_id] = connector

    def list_connectors(self) -> List[Dict[str, Any]]:
        return [c.health_info() for c in self._connectors.values()]

    def get(self, connector_id: str) -> ExternalDataConnector:
        if connector_id not in self._connectors:
            raise KeyError(f"Unknown connector '{connector_id}'.")
        return self._connectors[connector_id]


connector_registry = ConnectorRegistry()
connector_registry.register(PartnerCatalogConnectorStub())
connector_registry.register(PublicPricingFeedConnectorStub())
