"""External services infrastructure module.

Provides adapters and services for external service integrations.

Requirements: 4.7, 5.2, 5.3, 5.6, 15.3 - External service adapters.
"""

from kyc_api.infrastructure.external.address_lookup import (
    AddressLookupService,
    get_address_lookup_service,
)
from kyc_api.infrastructure.external.address_lookup_adapter import (
    AddressLookupAdapter,
    IndiaPostAdapter,
)

__all__ = [
    "AddressLookupService",
    "get_address_lookup_service",
    "AddressLookupAdapter",
    "IndiaPostAdapter",
]
