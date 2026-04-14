"""Centralized configuration system with environment-based overrides.

Requirements: 12.1, 12.2, 12.4, 12.5, 14.5 - Centralized configuration with secure defaults.
"""

from __future__ import annotations

import logging
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized configuration with environment overrides and secure defaults.
    
    All security-sensitive configurations default to the most restrictive option,
    following the principle of "secure by default".
    """
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )
    
    # Environment
    environment: str = Field(
        default="development",
        description="Deployment environment (development, staging, production)",
    )
    debug: bool = Field(
        default=False,
        description="Enable debug mode (secure default: disabled)",
    )
    
    # Server Configuration
    host: str = Field(default="0.0.0.0", description="Server host")
    port: int = Field(default=5000, description="Server port")
    workers: int = Field(default=2, description="Number of Gunicorn workers")
    threads: int = Field(default=6, description="Threads per worker")
    
    # Model Paths
    aadhaar_front_weights: str = Field(
        default="weights/best.pt",
        description="Path to Aadhaar front detection model",
    )
    aadhaar_back_weights: str = Field(
        default="weights/best2.pt",
        description="Path to Aadhaar back detection model",
    )
    pan_weights: str = Field(
        default="weights/best3.pt",
        description="Path to PAN detection model",
    )
    segmentation_weights: str = Field(
        default="weights/segementation_weights.pt",
        description="Path to segmentation model",
    )
    classification_weights: str = Field(
        default="weights/classification.pt",
        description="Path to classification model",
    )
    
    # External Services
    gcp_credentials_path: Optional[str] = Field(
        default=None,
        alias="GOOGLE_APPLICATION_CREDENTIALS",
        description="Path to GCP service account credentials",
    )
    aws_region: str = Field(
        default="ap-south-1",
        description="AWS region for services",
    )
    address_lookup_url: Optional[str] = Field(
        default=None,
        description="URL for address lookup service (replaces hardcoded IP)",
    )
    
    # Logging Configuration (Requirements 6.9, 6.10)
    log_level: str = Field(default="INFO", description="Logging level")
    log_format: str = Field(default="json", description="Log output format")
    log_folder: str = Field(default="logs", description="Directory for log files")
    log_retention_days: int = Field(
        default=30,
        description="Number of days to retain log files",
    )
    temp_folder: str = Field(default="/tmp", description="Temporary file directory")
    
    # Performance Configuration
    request_timeout: int = Field(
        default=60,
        description="Request timeout in seconds",
    )
    model_inference_timeout: int = Field(
        default=30,
        description="ML model inference timeout in seconds",
    )
    
    # Security Configuration (Requirement 14.5 - Secure Defaults)
    rate_limit_requests_per_minute: int = Field(
        default=60,
        description="Rate limit: requests per minute per client",
    )
    max_image_size_mb: int = Field(
        default=10,
        description="Maximum allowed image size in MB",
    )
    max_request_size_mb: int = Field(
        default=15,
        description="Maximum allowed request payload size in MB",
    )
    enable_cors: bool = Field(
        default=False,
        description="Enable CORS (secure default: disabled)",
    )
    allowed_origins: str = Field(
        default="",
        description="Comma-separated list of allowed CORS origins",
    )
    
    # Resource Protection (Requirement 14.3)
    max_concurrent_requests: int = Field(
        default=100,
        description="Maximum concurrent requests",
    )
    request_queue_size: int = Field(
        default=50,
        description="Request queue size for overflow",
    )
    memory_limit_mb: int = Field(
        default=4096,
        description="Memory limit in MB",
    )
    
    # AWS Secrets Manager (Requirement 12.3)
    use_secrets_manager: bool = Field(
        default=False,
        description="Enable AWS Secrets Manager integration",
    )
    secrets_manager_prefix: str = Field(
        default="kyc-api",
        description="Prefix for secrets in AWS Secrets Manager",
    )
    
    @field_validator("environment")
    @classmethod
    def validate_environment(cls, v: str) -> str:
        """Validate environment is one of allowed values."""
        allowed = {"development", "staging", "production"}
        if v.lower() not in allowed:
            raise ValueError(f"environment must be one of {allowed}, got '{v}'")
        return v.lower()
    
    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate log level is valid."""
        allowed = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        if v.upper() not in allowed:
            raise ValueError(f"log_level must be one of {allowed}, got '{v}'")
        return v.upper()
    
    @field_validator("log_format")
    @classmethod
    def validate_log_format(cls, v: str) -> str:
        """Validate log format is valid."""
        allowed = {"json", "text", "logcat"}
        if v.lower() not in allowed:
            raise ValueError(f"log_format must be one of {allowed}, got '{v}'")
        return v.lower()
    
    @model_validator(mode="after")
    def validate_model_paths(self) -> "Settings":
        """Validate model paths exist in production environment."""
        if self.environment == "production":
            model_paths = [
                ("aadhaar_front_weights", self.aadhaar_front_weights),
                ("aadhaar_back_weights", self.aadhaar_back_weights),
                ("pan_weights", self.pan_weights),
                ("segmentation_weights", self.segmentation_weights),
                ("classification_weights", self.classification_weights),
            ]
            missing = []
            for name, path in model_paths:
                if not Path(path).exists():
                    missing.append(f"{name}: {path}")
            
            if missing:
                # Log warning but don't fail - models may be loaded from S3
                logging.warning(
                    f"Model paths not found locally (may be loaded from remote): {missing}"
                )
        return self
    
    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.environment == "production"
    
    @property
    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self.environment == "development"
    
    @property
    def allowed_origins_list(self) -> list[str]:
        """Get allowed origins as a list."""
        if not self.allowed_origins:
            return []
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]
    
    @property
    def max_image_size_bytes(self) -> int:
        """Get max image size in bytes."""
        return self.max_image_size_mb * 1024 * 1024
    
    @property
    def max_request_size_bytes(self) -> int:
        """Get max request size in bytes."""
        return self.max_request_size_mb * 1024 * 1024
    
    @property
    def memory_limit_bytes(self) -> int:
        """Get memory limit in bytes."""
        return self.memory_limit_mb * 1024 * 1024
    
    def get_log_level_int(self) -> int:
        """Get log level as integer for logging module."""
        return getattr(logging, self.log_level)


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance.
    
    Uses lru_cache to ensure settings are loaded once and reused.
    Call get_settings.cache_clear() to reload settings if needed.
    """
    return Settings()


def validate_settings_at_startup() -> tuple[bool, list[str]]:
    """Validate settings at application startup.
    
    Requirements: 12.5 - Validate configuration at startup and fail fast.
    
    Returns:
        Tuple of (is_valid, list of error messages)
    """
    errors: list[str] = []
    
    try:
        settings = get_settings()
        
        # Validate required paths in production
        if settings.is_production:
            if not settings.gcp_credentials_path:
                errors.append("GCP credentials path required in production")
            elif not Path(settings.gcp_credentials_path).exists():
                errors.append(f"GCP credentials file not found: {settings.gcp_credentials_path}")
        
        # Validate log folder is writable
        log_folder = Path(settings.log_folder)
        try:
            log_folder.mkdir(parents=True, exist_ok=True)
            test_file = log_folder / ".write_test"
            test_file.touch()
            test_file.unlink()
        except (OSError, PermissionError) as e:
            errors.append(f"Log folder not writable: {settings.log_folder} - {e}")
        
        # Validate temp folder is writable
        temp_folder = Path(settings.temp_folder)
        try:
            temp_folder.mkdir(parents=True, exist_ok=True)
        except (OSError, PermissionError) as e:
            errors.append(f"Temp folder not writable: {settings.temp_folder} - {e}")
        
    except Exception as e:
        errors.append(f"Configuration validation failed: {e}")
    
    return len(errors) == 0, errors
