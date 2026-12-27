"""Registry of real vendor adapters. Simulated vendors live in test code and are never registered here."""
from __future__ import annotations

from .apollo import ApolloAdapter
from .base import VendorAdapter
from .companyenrich import CompanyEnrichAdapter

_REGISTRY = {"apollo": ApolloAdapter, "companyenrich": CompanyEnrichAdapter}
VENDOR_IDS = tuple(_REGISTRY)


def get_adapter(vendor_id: str) -> VendorAdapter:
    return _REGISTRY[vendor_id]()
