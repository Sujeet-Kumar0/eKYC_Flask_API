"""AWS Secrets Manager integration for secure secrets retrieval.

Requirements: 12.3, 12.6 - Secrets Manager integration with masking.
"""

from __future__ import annotations

import json
import logging
import re
from functools import lru_cache
from typing import Any, Optional

logger = logging.getLogger(__name__)


class SecretsManager:
    """AWS Secrets Manager client wrapper.
    
    Provides secure retrieval of secrets with caching and masking support.
    """
    
    _instance: Optional["SecretsManager"] = None
    
    # Patterns for sensitive keys that should be masked
    SENSITIVE_PATTERNS = [
        re.compile(r".*password.*", re.IGNORECASE),
        re.compile(r".*secret.*", re.IGNORECASE),
        re.compile(r".*key.*", re.IGNORECASE),
        re.compile(r".*token.*", re.IGNORECASE),
        re.compile(r".*credential.*", re.IGNORECASE),
        re.compile(r".*api[_-]?key.*", re.IGNORECASE),
        re.compile(r".*auth.*", re.IGNORECASE),
        re.compile(r".*private.*", re.IGNORECASE),
    ]
    
    def __new__(cls, region: str = "ap-south-1") -> "SecretsManager":
        """Singleton pattern for secrets manager."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self, region: str = "ap-south-1") -> None:
        """Initialize secrets manager client."""
        if self._initialized:
            return
        
        self._region = region
        self._client: Any = None
        self._cache: dict[str, Any] = {}
        self._initialized = True
    
    def _get_client(self) -> Any:
        """Lazy initialization of boto3 client."""
        if self._client is None:
            try:
                import boto3
                self._client = boto3.client(
                    "secretsmanager",
                    region_name=self._region,
                )
            except ImportError:
                logger.warning("boto3 not installed, secrets manager unavailable")
                raise RuntimeError("boto3 required for Secrets Manager")
        return self._client
    
    def get_secret(self, secret_name: str, use_cache: bool = True) -> dict[str, Any]:
        """Retrieve a secret from AWS Secrets Manager.
        
        Args:
            secret_name: Name of the secret to retrieve
            use_cache: Whether to use cached value if available
            
        Returns:
            Dictionary containing secret key-value pairs
            
        Raises:
            RuntimeError: If secret retrieval fails
        """
        if use_cache and secret_name in self._cache:
            logger.debug(f"Using cached secret: {mask_secret_name(secret_name)}")
            return self._cache[secret_name]
        
        try:
            client = self._get_client()
            response = client.get_secret_value(SecretId=secret_name)
            
            # Parse secret string as JSON
            secret_string = response.get("SecretString", "{}")
            secret_data = json.loads(secret_string)
            
            # Cache the result
            self._cache[secret_name] = secret_data
            
            logger.info(f"Retrieved secret: {mask_secret_name(secret_name)}")
            return secret_data
            
        except Exception as e:
            # Log error without exposing secret name details
            logger.error(f"Failed to retrieve secret: {mask_secret_name(secret_name)}")
            raise RuntimeError(f"Secret retrieval failed for {mask_secret_name(secret_name)}") from e
    
    def get_secret_value(self, secret_name: str, key: str, default: Any = None) -> Any:
        """Get a specific value from a secret.
        
        Args:
            secret_name: Name of the secret
            key: Key within the secret to retrieve
            default: Default value if key not found
            
        Returns:
            The secret value or default
        """
        try:
            secret_data = self.get_secret(secret_name)
            return secret_data.get(key, default)
        except Exception:
            return default
    
    def clear_cache(self) -> None:
        """Clear the secrets cache."""
        self._cache.clear()
        logger.info("Secrets cache cleared")
    
    @classmethod
    def is_sensitive_key(cls, key: str) -> bool:
        """Check if a key name indicates sensitive data."""
        return any(pattern.match(key) for pattern in cls.SENSITIVE_PATTERNS)


def mask_secret_name(name: str) -> str:
    """Mask a secret name for safe logging.
    
    Requirements: 12.6 - Not expose secrets in logs.
    
    Args:
        name: Secret name to mask
        
    Returns:
        Masked secret name showing only first and last 2 characters
    """
    if len(name) <= 6:
        return "***"
    return f"{name[:2]}***{name[-2:]}"


def mask_secret_value(value: str, visible_chars: int = 4) -> str:
    """Mask a secret value for safe logging.
    
    Requirements: 12.6 - Not expose secrets in logs.
    
    Args:
        value: Secret value to mask
        visible_chars: Number of characters to show at start
        
    Returns:
        Masked value showing only first few characters
    """
    if not value:
        return "***"
    if len(value) <= visible_chars:
        return "***"
    return f"{value[:visible_chars]}***"


def mask_sensitive_data(data: dict[str, Any]) -> dict[str, Any]:
    """Mask sensitive values in a dictionary for safe logging.
    
    Requirements: 12.6 - Not expose secrets in logs.
    
    Args:
        data: Dictionary potentially containing sensitive data
        
    Returns:
        Dictionary with sensitive values masked
    """
    masked = {}
    for key, value in data.items():
        if SecretsManager.is_sensitive_key(key):
            if isinstance(value, str):
                masked[key] = mask_secret_value(value)
            else:
                masked[key] = "***"
        elif isinstance(value, dict):
            masked[key] = mask_sensitive_data(value)
        else:
            masked[key] = value
    return masked


@lru_cache()
def get_secrets_manager(region: str = "ap-south-1") -> SecretsManager:
    """Get cached secrets manager instance."""
    return SecretsManager(region=region)
