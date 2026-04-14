"""Infrastructure configuration module.

Provides centralized configuration management with environment-based overrides
and AWS Secrets Manager integration.

Requirements: 12.1, 12.2, 12.3, 12.4, 12.5, 12.6
"""

from kyc_api.infrastructure.config.secrets_manager import (
    SecretsManager,
    get_secrets_manager,
    mask_secret_name,
    mask_secret_value,
    mask_sensitive_data,
)
from kyc_api.infrastructure.config.settings import (
    Settings,
    get_settings,
    validate_settings_at_startup,
)

__all__ = [
    # Settings
    "Settings",
    "get_settings",
    "validate_settings_at_startup",
    # Secrets Manager
    "SecretsManager",
    "get_secrets_manager",
    "mask_secret_name",
    "mask_secret_value",
    "mask_sensitive_data",
]
