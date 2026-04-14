"""Flask application factory.

Creates and configures the Flask application with all blueprints and middleware.

Requirements: 4.6 - Flask application setup.
"""

from __future__ import annotations

from typing import Any, Optional

from flask import Flask

from kyc_api.app.flask.blueprints.aadhaar_bp import (
    aadhaar_bp,
    configure_aadhaar_blueprint,
)
from kyc_api.app.flask.blueprints.face_match_bp import (
    configure_face_match_blueprint,
    face_match_bp,
)
from kyc_api.app.flask.blueprints.health_bp import get_health_checker, health_bp
from kyc_api.app.flask.blueprints.pan_bp import configure_pan_blueprint, pan_bp
from kyc_api.app.flask.middleware import (
    ErrorHandlingMiddleware,
    RateLimitingMiddleware,
    RequestContextMiddleware,
    SchemaValidationMiddleware,
    init_memory_tracking,
)
from kyc_api.infrastructure.logging.file_logging import configure_file_logging
from kyc_api.infrastructure.logging.structured_logger import StructuredFormatter, get_logger

logger = get_logger(__name__)


def create_app(
    config: Optional[dict[str, Any]] = None,
    initialize_services: bool = True,
) -> Flask:
    """Create and configure Flask application.
    
    Args:
        config: Optional configuration overrides
        initialize_services: Whether to initialize singleton services
        
    Returns:
        Configured Flask application
    """
    app = Flask(__name__)
    
    # Load configuration
    _configure_app(app, config)
    
    # Initialize middleware
    _init_middleware(app)
    
    # Register blueprints
    _register_blueprints(app)
    
    # Initialize services if requested
    if initialize_services:
        _init_services(app)
    
    logger.info("Flask application created successfully")
    
    return app


def _configure_app(app: Flask, config: Optional[dict[str, Any]] = None) -> None:
    """Configure Flask application settings.
    
    Args:
        app: Flask application
        config: Optional configuration overrides
    """
    # Default configuration
    app.config.update({
        "JSON_SORT_KEYS": False,
        "MAX_CONTENT_LENGTH": 15 * 1024 * 1024,  # 15MB max request size
    })
    
    # Try to load settings from infrastructure config
    try:
        from kyc_api.infrastructure.config import get_settings
        settings = get_settings()
        
        app.config.update({
            "DEBUG": settings.debug,
            "MAX_CONTENT_LENGTH": settings.max_request_size_mb * 1024 * 1024,
        })
        
        # Store settings reference
        app.config["SETTINGS"] = settings
        
        # Initialize file logging
        _init_file_logging(settings)
        
    except ImportError:
        logger.warning("Settings not available, using defaults")
    
    # Apply any overrides
    if config:
        app.config.update(config)


def _init_file_logging(settings: Any) -> None:
    """Initialize file-based logging and configure Flask's logger.
    
    Args:
        settings: Application settings
    """
    import logging
    from kyc_api.infrastructure.logging.structured_logger import StructuredFormatter
    
    try:
        # Configure root logger with structured formatting
        root_logger = logging.getLogger()
        root_logger.setLevel(getattr(logging, settings.log_level, logging.INFO))
        
        # Remove default handlers to avoid duplicates
        for handler in root_logger.handlers[:]:
            root_logger.removeHandler(handler)
        
        # Add console handler with structured JSON format
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(StructuredFormatter())
        root_logger.addHandler(console_handler)
        
        # Initialize file logging service
        file_logging_service = configure_file_logging(settings)
        file_logging_service.add_to_logger(root_logger)
        
        logger.info(f"Logging configured: console + file ({settings.log_folder}/app.log)")
        
    except Exception as e:
        logger.warning(f"Failed to initialize file logging: {e}")


def _init_middleware(app: Flask) -> None:
    """Initialize all middleware.
    
    Args:
        app: Flask application
    """
    # Request context middleware (must be first)
    RequestContextMiddleware(app)
    
    # Error handling middleware
    ErrorHandlingMiddleware(app)
    
    # Schema validation middleware
    SchemaValidationMiddleware(app)
    
    # Rate limiting middleware
    settings = app.config.get("SETTINGS")
    requests_per_minute = 60
    if settings:
        requests_per_minute = getattr(settings, "rate_limit_requests_per_minute", 60)
    
    RateLimitingMiddleware(
        app,
        requests_per_minute=requests_per_minute,
        exempt_paths=["/health", "/ready"],
    )
    
    # Memory tracking middleware
    init_memory_tracking(app)
    
    logger.debug("Middleware initialized")


def _register_blueprints(app: Flask) -> None:
    """Register all blueprints.
    
    Args:
        app: Flask application
    """
    # Health and maintenance endpoints (no prefix)
    app.register_blueprint(health_bp)
    
    # API blueprints
    app.register_blueprint(aadhaar_bp)
    app.register_blueprint(pan_bp)
    app.register_blueprint(face_match_bp)
    
    logger.debug("Blueprints registered")


def _init_services(app: Flask) -> None:
    """Initialize singleton services and configure blueprints.
    
    Args:
        app: Flask application
    """
    settings = app.config.get("SETTINGS")
    
    # Initialize model registry
    model_registry = None
    try:
        from kyc_api.infrastructure.ml import ModelRegistry
        model_registry = ModelRegistry()
        if settings:
            model_registry.initialize(settings)
        logger.info("ModelRegistry initialized")
    except ImportError:
        logger.warning("ModelRegistry not available")
    except Exception as e:
        logger.error(f"Failed to initialize ModelRegistry: {e}")
    
    # Initialize text extractor service
    text_extractor = None
    try:
        from kyc_api.infrastructure.ocr import TextExtractorService
        text_extractor = TextExtractorService()
        logger.info("TextExtractorService initialized")
    except ImportError:
        logger.warning("TextExtractorService not available")
    except Exception as e:
        logger.error(f"Failed to initialize TextExtractorService: {e}")
    
    # Initialize address lookup service
    address_lookup = None
    try:
        from kyc_api.infrastructure.external import AddressLookupService
        address_lookup = AddressLookupService()
        logger.info("AddressLookupService initialized")
    except ImportError:
        logger.warning("AddressLookupService not available")
    except Exception as e:
        logger.error(f"Failed to initialize AddressLookupService: {e}")
    
    # Configure health checker
    health_checker = get_health_checker()
    health_checker.configure(
        model_registry=model_registry,
        text_extractor=text_extractor,
        address_lookup=address_lookup,
    )
    
    # Initialize and configure use cases
    _configure_use_cases(
        model_registry=model_registry,
        text_extractor=text_extractor,
        address_lookup=address_lookup,
    )
    
    logger.info("Services initialized")


def _configure_use_cases(
    model_registry: Any = None,
    text_extractor: Any = None,
    address_lookup: Any = None,
) -> None:
    """Configure use cases with their dependencies.
    
    Args:
        model_registry: ModelRegistry instance
        text_extractor: TextExtractorService instance
        address_lookup: AddressLookupService instance
    """
    # Import adapters
    classification_adapter = None
    segmentation_adapter = None
    detection_adapter = None
    ocr_adapter = None
    face_matching_adapter = None
    address_lookup_adapter = None
    
    try:
        from kyc_api.infrastructure.ml import (
            ClassificationAdapter,
            SegmentationAdapter,
            YOLODetector,
        )
        if model_registry and model_registry.is_ready():
            classification_adapter = ClassificationAdapter(model_registry)
            segmentation_adapter = SegmentationAdapter(model_registry)
            detection_adapter = YOLODetector(model_registry)
    except ImportError:
        logger.warning("ML adapters not available")
    
    try:
        from kyc_api.infrastructure.ocr import GCPVisionAdapter
        ocr_adapter = GCPVisionAdapter()
    except ImportError:
        logger.warning("OCR adapter not available")
    
    try:
        from kyc_api.infrastructure.face_matching import DeepFaceAdapter
        face_matching_adapter = DeepFaceAdapter()
    except ImportError:
        logger.warning("Face matching adapter not available")
    
    try:
        from kyc_api.infrastructure.external import AddressLookupAdapter
        address_lookup_adapter = AddressLookupAdapter()
    except ImportError:
        logger.warning("Address lookup adapter not available")
    
    # Create use cases
    from kyc_api.application.use_cases import (
        ExtractAadhaarBackUseCase,
        ExtractAadhaarFrontUseCase,
        ExtractPANUseCase,
        MaskAadhaarUseCase,
        MatchFacesUseCase,
    )
    
    # Aadhaar front use case
    aadhaar_front_use_case = ExtractAadhaarFrontUseCase(
        classifier=classification_adapter,
        segmenter=segmentation_adapter,
        detector=detection_adapter,
        ocr=ocr_adapter,
    )
    
    # Aadhaar back use case
    aadhaar_back_use_case = ExtractAadhaarBackUseCase(
        classifier=classification_adapter,
        segmenter=segmentation_adapter,
        detector=detection_adapter,
        ocr=ocr_adapter,
        address_lookup=address_lookup_adapter,
    )
    
    # Mask Aadhaar use case
    mask_aadhaar_use_case = MaskAadhaarUseCase(
        detector=detection_adapter,
    )
    
    # Configure Aadhaar blueprint
    configure_aadhaar_blueprint(
        aadhaar_front_use_case=aadhaar_front_use_case,
        aadhaar_back_use_case=aadhaar_back_use_case,
        mask_aadhaar_use_case=mask_aadhaar_use_case,
    )
    
    # PAN use case
    pan_use_case = ExtractPANUseCase(
        classifier=classification_adapter,
        segmenter=segmentation_adapter,
        detector=detection_adapter,
        ocr=ocr_adapter,
    )
    
    # Configure PAN blueprint
    configure_pan_blueprint(pan_use_case=pan_use_case)
    
    # Face matching use case
    face_match_use_case = MatchFacesUseCase(
        primary_matcher=face_matching_adapter,
        fallback_matcher=None,  # AWS Rekognition as fallback
    )
    
    # Configure face matching blueprint
    configure_face_match_blueprint(face_match_use_case=face_match_use_case)
    
    logger.debug("Use cases configured")
