# Design Document

## Overview

This design document describes the comprehensive modernization of the KYC-API project, transforming it from a monolithic Flask application into a well-structured, production-ready AI/ML backend system following Clean/Hexagonal architecture principles.

The modernization addresses:
- **Build System**: Migration to Poetry for dependency management
- **Architecture**: Restructuring to Clean Architecture with strict layer separation
- **Infrastructure**: Multi-environment deployment (Local, Docker, AWS Lambda via CDK)
- **Observability**: Structured logging, metrics, and distributed tracing
- **Quality**: Comprehensive testing, profiling gates, and CI/CD pipelines
- **Security**: Input validation, dependency scanning, and resource protection

## Architecture

### Target Architecture: Clean/Hexagonal Architecture

The system will be restructured into four distinct layers with strict dependency rules:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              APP LAYER                                       │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │   Flask     │  │   Lambda    │  │   Health    │  │   OpenAPI   │        │
│  │  Blueprints │  │   Handler   │  │  Endpoints  │  │   Schemas   │        │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘  └─────────────┘        │
└─────────┼────────────────┼────────────────┼─────────────────────────────────┘
          │                │                │
          ▼                ▼                ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           APPLICATION LAYER                                  │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │   Use Cases │  │   Services  │  │    DTOs     │  │   Ports     │        │
│  │  (Commands) │  │ (Orchestr.) │  │  (Request/  │  │ (Interfaces)│        │
│  │             │  │             │  │  Response)  │  │             │        │
│  └──────┬──────┘  └──────┬──────┘  └─────────────┘  └──────┬──────┘        │
└─────────┼────────────────┼───────────────────────────────────┼──────────────┘
          │                │                                   │
          ▼                ▼                                   ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                             DOMAIN LAYER                                     │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │  Entities   │  │   Value     │  │  Domain     │  │  Validators │        │
│  │ (Aadhaar,   │  │  Objects    │  │  Services   │  │ (Aadhaar,   │        │
│  │  PAN, etc.) │  │ (Address)   │  │             │  │  PAN check) │        │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘        │
└─────────────────────────────────────────────────────────────────────────────┘
          ▲                ▲                                   ▲
          │                │                                   │
┌─────────┼────────────────┼───────────────────────────────────┼──────────────┐
│         │    INFRASTRUCTURE LAYER                            │              │
│  ┌──────┴──────┐  ┌─────────────┐  ┌─────────────┐  ┌───────┴─────┐        │
│  │  ML Models  │  │   External  │  │   Config    │  │  Logging/   │        │
│  │  (YOLO,     │  │   Services  │  │   Secrets   │  │  Metrics    │        │
│  │  DeepFace)  │  │  (GCP, AWS) │  │             │  │             │        │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘        │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Dependency Rules

1. **Domain Layer**: No dependencies on other layers. Contains pure business logic.
2. **Application Layer**: Depends only on Domain Layer. Orchestrates use cases.
3. **Infrastructure Layer**: Implements interfaces defined in Application Layer.
4. **App Layer**: Depends on Application Layer for use case execution. Contains Flask/Lambda handlers.

### Directory Structure

```
kyc-api/
├── pyproject.toml                    # Poetry configuration
├── poetry.lock                       # Locked dependencies
├── openapi/
│   └── kyc-api.yaml                  # OpenAPI specification
├── src/
│   └── kyc_api/
│       ├── __init__.py
│       ├── domain/                   # Domain Layer
│       │   ├── __init__.py
│       │   ├── entities/
│       │   │   ├── aadhaar.py
│       │   │   ├── pan.py
│       │   │   └── face_match.py
│       │   ├── value_objects/
│       │   │   ├── address.py
│       │   │   └── confidence.py
│       │   ├── validators/
│       │   │   ├── aadhaar_validator.py
│       │   │   └── pan_validator.py
│       │   └── services/
│       │       └── document_service.py
│       ├── application/              # Application Layer
│       │   ├── __init__.py
│       │   ├── ports/                # Interfaces (Ports)
│       │   │   ├── ocr_port.py
│       │   │   ├── face_matching_port.py
│       │   │   └── address_lookup_port.py
│       │   ├── use_cases/
│       │   │   ├── extract_aadhaar_front.py
│       │   │   ├── extract_aadhaar_back.py
│       │   │   ├── extract_pan.py
│       │   │   └── match_faces.py
│       │   ├── services/
│       │   │   └── ocr_orchestrator.py
│       │   └── dto/
│       │       ├── requests.py
│       │       └── responses.py
│       ├── infrastructure/           # Infrastructure Layer
│       │   ├── __init__.py
│       │   ├── ml/
│       │   │   ├── yolo_detector.py
│       │   │   ├── classification_model.py
│       │   │   ├── segmentation_model.py
│       │   │   └── model_registry.py
│       │   ├── ocr/
│       │   │   ├── gcp_vision_adapter.py
│       │   │   └── text_extractor.py
│       │   ├── face_matching/
│       │   │   ├── deepface_adapter.py
│       │   │   └── aws_rekognition_adapter.py
│       │   ├── external/
│       │   │   └── address_lookup_adapter.py
│       │   ├── config/
│       │   │   ├── settings.py
│       │   │   └── secrets_manager.py
│       │   ├── logging/
│       │   │   ├── structured_logger.py
│       │   │   └── correlation.py
│       │   └── metrics/
│       │       └── metrics_emitter.py
│       └── app/                       # App Layer (was Presentation)
│           ├── __init__.py
│           ├── flask/
│           │   ├── app.py
│           │   ├── blueprints/
│           │   │   ├── aadhaar_bp.py
│           │   │   ├── pan_bp.py
│           │   │   ├── face_match_bp.py
│           │   │   └── health_bp.py
│           │   ├── middleware/
│           │   │   ├── error_handler.py
│           │   │   ├── request_context.py
│           │   │   └── schema_validator.py
│           │   └── schemas/
│           │       └── generated/    # Auto-generated from OpenAPI
│           └── lambda/
│               └── handler.py
├── training/                         # ML Training Code (separate lifecycle)
│   ├── __init__.py
│   ├── datasets/
│   ├── models/
│   └── scripts/
├── tests/
│   ├── unit/
│   ├── integration/
│   └── property/
├── infra/                            # CDK Infrastructure
│   ├── app.py
│   └── stacks/
│       └── kyc_api_stack.py
├── docker/
│   ├── Dockerfile
│   └── docker-compose.yml
└── .github/
    └── workflows/
        └── ci-cd.yml
```

## Components and Interfaces

### Singleton Services

#### Text Extractor Service (Singleton with Thread Pool)

```python
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from typing import Optional
from abc import ABC, abstractmethod
import atexit

class OCRPort(ABC):
    """Port interface for OCR services."""
    
    @abstractmethod
    def extract_text(self, image: bytes) -> str:
        pass

class TextExtractorService:
    """Singleton text extractor with dedicated thread pool."""
    
    _instance: Optional['TextExtractorService'] = None
    _lock: Lock = Lock()
    
    def __new__(cls) -> 'TextExtractorService':
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._executor = ThreadPoolExecutor(max_workers=4)
                    cls._instance._ocr_adapter: Optional[OCRPort] = None
                    # Register cleanup on application shutdown (Requirement 5.6)
                    atexit.register(cls._instance.shutdown)
        return cls._instance
    
    def configure(self, ocr_adapter: OCRPort) -> None:
        """Configure the OCR adapter."""
        self._ocr_adapter = ocr_adapter
    
    def extract_text_async(self, image: bytes) -> 'Future[str]':
        """Submit text extraction to thread pool."""
        return self._executor.submit(self._ocr_adapter.extract_text, image)
    
    def shutdown(self) -> None:
        """Cleanup resources on shutdown (Requirement 5.6)."""
        if hasattr(self, '_executor') and self._executor:
            self._executor.shutdown(wait=True)
            self._executor = None
    
    def is_ready(self) -> bool:
        """Check if service is operational."""
        return self._ocr_adapter is not None and self._executor is not None
```

#### Address Lookup Service (Singleton with Thread Pool)

```python
class AddressLookupService:
    """Singleton address lookup with dedicated thread pool."""
    
    _instance: Optional['AddressLookupService'] = None
    _lock: Lock = Lock()
    
    def __new__(cls) -> 'AddressLookupService':
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._executor = ThreadPoolExecutor(max_workers=2)
                    cls._instance._adapter: Optional['AddressLookupPort'] = None
                    # Register cleanup on application shutdown (Requirement 5.6)
                    atexit.register(cls._instance.shutdown)
        return cls._instance
    
    def lookup_by_pincode_async(self, pincode: str) -> 'Future[AddressDetails]':
        """Submit pincode lookup to thread pool."""
        return self._executor.submit(self._adapter.lookup_by_pincode, pincode)
    
    def shutdown(self) -> None:
        """Cleanup resources on shutdown (Requirement 5.6)."""
        if hasattr(self, '_executor') and self._executor:
            self._executor.shutdown(wait=True)
            self._executor = None
    
    def is_ready(self) -> bool:
        """Check if service is operational."""
        return self._adapter is not None and self._executor is not None
```

### Model Registry with Lambda Optimization

The ModelRegistry is designed to work efficiently in AWS Lambda environments (Requirements 3.4, 3.9, 3.10):

```python
from typing import Dict, Optional
from threading import Lock
from ultralytics import YOLO
import atexit
import gc
import torch

class ModelRegistry:
    """Singleton registry for ML models optimized for Lambda container reuse."""
    
    _instance: Optional['ModelRegistry'] = None
    _lock: Lock = Lock()
    
    def __new__(cls) -> 'ModelRegistry':
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._models: Dict[str, YOLO] = {}
                    cls._instance._initialized = False
                    cls._instance._load_times: Dict[str, float] = {}
                    # Register cleanup on shutdown (Requirement 5.6)
                    atexit.register(cls._instance.shutdown)
        return cls._instance
    
    def initialize(self, config: 'Settings', startup_tracker: Optional['LambdaStartupTracker'] = None) -> None:
        """Load all models at startup (once per Lambda container)."""
        if self._initialized:
            return
        
        import time
        
        model_configs = [
            ('aadhaar_front', config.aadhaar_front_weights),
            ('aadhaar_back', config.aadhaar_back_weights),
            ('pan', config.pan_weights),
            ('segmentation', config.segmentation_weights),
            ('classification', config.classification_weights),
        ]
        
        for name, weights_path in model_configs:
            start = time.perf_counter()
            self._models[name] = YOLO(weights_path)
            duration_ms = (time.perf_counter() - start) * 1000
            self._load_times[name] = duration_ms
            
            if startup_tracker:
                startup_tracker.record_model_load(name, duration_ms)
        
        self._initialized = True
    
    def get_model(self, name: str) -> YOLO:
        """Get a loaded model by name."""
        if not self._initialized:
            raise RuntimeError("ModelRegistry not initialized")
        return self._models[name]
    
    def is_ready(self) -> bool:
        """Check if all models are loaded."""
        return self._initialized and len(self._models) > 0
    
    def get_load_times(self) -> Dict[str, float]:
        """Get model load times for metrics."""
        return self._load_times.copy()
    
    def shutdown(self) -> None:
        """Cleanup model resources on shutdown (Requirement 5.6)."""
        for model in self._models.values():
            del model
        self._models.clear()
        self._initialized = False
        
        # Clear CUDA cache if available
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        gc.collect()
```
```

### Port Interfaces (Application Layer)

```python
from abc import ABC, abstractmethod
from typing import List, Tuple
from dataclasses import dataclass

@dataclass
class BoundingBox:
    x1: int
    y1: int
    x2: int
    y2: int
    confidence: float
    label: int

class ObjectDetectionPort(ABC):
    """Port for object detection (YOLO)."""
    
    @abstractmethod
    def detect(self, image: bytes) -> List[BoundingBox]:
        pass

class ClassificationPort(ABC):
    """Port for document classification."""
    
    @abstractmethod
    def classify(self, image: bytes) -> Tuple[int, float]:
        """Returns (class_id, confidence)."""
        pass

class SegmentationPort(ABC):
    """Port for document segmentation."""
    
    @abstractmethod
    def segment(self, image: bytes, target_class: int) -> Tuple[bytes, float]:
        """Returns (cropped_image, confidence)."""
        pass

class FaceMatchingPort(ABC):
    """Port for face matching services."""
    
    @abstractmethod
    def compare_faces(self, image1: bytes, image2: bytes) -> 'FaceMatchResult':
        pass

class AddressLookupPort(ABC):
    """Port for address lookup services."""
    
    @abstractmethod
    def lookup_by_pincode(self, pincode: str) -> 'AddressDetails':
        pass
```

### Structured Logging

```python
import logging
import json
from datetime import datetime
from typing import Optional
from contextvars import ContextVar
from dataclasses import dataclass, asdict
from logging.handlers import TimedRotatingFileHandler, QueueHandler, QueueListener
from queue import Queue
import threading
import atexit

# Context variables for request tracing
request_id_var: ContextVar[str] = ContextVar('request_id', default='')
client_id_var: ContextVar[str] = ContextVar('client_id', default='')
correlation_id_var: ContextVar[str] = ContextVar('correlation_id', default='')
trace_id_var: ContextVar[str] = ContextVar('trace_id', default='')
span_id_var: ContextVar[str] = ContextVar('span_id', default='')

@dataclass
class LogContext:
    request_id: str
    client_id: str
    correlation_id: str
    thread_id: int
    timestamp: str
    level: str
    file_location: str
    line_number: int
    message: str
    trace_id: Optional[str] = None
    span_id: Optional[str] = None
    extra: Optional[dict] = None

class StructuredFormatter(logging.Formatter):
    """JSON formatter with contextual information."""
    
    def format(self, record: logging.LogRecord) -> str:
        context = LogContext(
            request_id=request_id_var.get(),
            client_id=client_id_var.get(),
            correlation_id=correlation_id_var.get(),
            thread_id=record.thread,
            timestamp=datetime.utcnow().isoformat() + 'Z',
            level=record.levelname,
            file_location=record.pathname,
            line_number=record.lineno,
            message=record.getMessage(),
            trace_id=trace_id_var.get() or None,
            span_id=span_id_var.get() or None,
            extra=getattr(record, 'extra', None)
        )
        return json.dumps(asdict(context))

def get_logger(name: str) -> logging.Logger:
    """Get a configured structured logger."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(StructuredFormatter())
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger
```

### Log File Persistence and Download

To support log file persistence and download (Requirements 6.9-6.16), the system implements file-based logging with rotation and crash-safe handling:

```python
from pathlib import Path
import shutil
import signal
import sys
from typing import Optional

class CrashSafeFileHandler(TimedRotatingFileHandler):
    """
    File handler with immediate flush for crash safety.
    Ensures logs are written to disk immediately for critical levels.
    """
    
    CRITICAL_LEVELS = {logging.ERROR, logging.CRITICAL}
    
    def __init__(self, *args, flush_level: int = logging.DEBUG, **kwargs):
        super().__init__(*args, **kwargs)
        self._flush_level = flush_level
    
    def emit(self, record: logging.LogRecord) -> None:
        """Emit a record with immediate flush for critical levels (Requirement 6.16)."""
        super().emit(record)
        
        # Immediate flush for critical levels or if configured
        if record.levelno >= self._flush_level or record.levelno in self.CRITICAL_LEVELS:
            self.flush()


class FileLoggingService:
    """Singleton service for file-based logging with rotation and crash safety."""
    
    _instance: Optional['FileLoggingService'] = None
    _lock: threading.Lock = threading.Lock()
    
    def __new__(cls) -> 'FileLoggingService':
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def initialize(self, config: 'Settings') -> None:
        """Initialize file logging with configuration."""
        if self._initialized:
            return
        
        self._log_folder = Path(config.log_folder)
        self._log_folder.mkdir(parents=True, exist_ok=True)
        self._log_file = self._log_folder / "app.log"
        self._backup_count = config.log_retention_days
        self._temp_zip_path = Path(config.temp_folder) / "logs.zip"
        
        # Create async logging queue
        self._log_queue: Queue = Queue()
        
        # Create crash-safe file handler with time-based rotation (Requirements 6.9, 6.10, 6.13, 6.16)
        self._file_handler = CrashSafeFileHandler(
            str(self._log_file),
            when="midnight",
            backupCount=self._backup_count,
            flush_level=logging.INFO  # Flush INFO and above immediately
        )
        self._file_handler.setLevel(logging.DEBUG)
        self._file_handler.setFormatter(StructuredFormatter())
        
        # Create queue listener for async logging (Requirement 6.12)
        self._queue_listener = QueueListener(
            self._log_queue,
            self._file_handler,
            respect_handler_level=True
        )
        self._queue_listener.start()
        
        # Register signal handlers for graceful shutdown (Requirements 6.14, 6.15)
        self._register_signal_handlers()
        
        # Register cleanup with atexit as fallback
        atexit.register(self.shutdown)
        self._initialized = True
    
    def _register_signal_handlers(self) -> None:
        """Register signal handlers for graceful log flushing on termination."""
        def graceful_shutdown(signum, frame):
            """Handle termination signals by flushing logs before exit."""
            logger = logging.getLogger(__name__)
            logger.info(f"Received signal {signum}, flushing logs before shutdown")
            self.shutdown()
            sys.exit(0)
        
        # Register handlers for common termination signals (Requirement 6.15)
        signal.signal(signal.SIGTERM, graceful_shutdown)
        signal.signal(signal.SIGINT, graceful_shutdown)
        
        # SIGHUP for log rotation trigger (Unix only)
        if hasattr(signal, 'SIGHUP'):
            signal.signal(signal.SIGHUP, lambda s, f: self._file_handler.doRollover())
    
    def get_queue_handler(self) -> QueueHandler:
        """Get queue handler for async logging."""
        return QueueHandler(self._log_queue)
    
    def flush_all(self) -> None:
        """Force flush all pending log entries to disk (Requirement 6.13)."""
        if hasattr(self, '_file_handler') and self._file_handler:
            self._file_handler.flush()
    
    def download_logs_as_zip(self) -> Path:
        """Create ZIP archive of log files for download (Requirement 6.11)."""
        # Flush pending logs before creating archive
        self.flush_all()
        
        # Ensure temp directory exists
        self._temp_zip_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Create ZIP archive
        zip_base = str(self._temp_zip_path)[:-4]  # Remove .zip extension
        shutil.make_archive(zip_base, "zip", str(self._log_folder))
        
        return self._temp_zip_path
    
    def shutdown(self) -> None:
        """Gracefully shutdown logging, ensuring all logs are flushed (Requirement 6.14)."""
        if hasattr(self, '_queue_listener') and self._queue_listener:
            # Stop the queue listener (this flushes pending messages)
            self._queue_listener.stop()
            self._queue_listener = None
        
        if hasattr(self, '_file_handler') and self._file_handler:
            # Final flush and close
            self._file_handler.flush()
            self._file_handler.close()
            self._file_handler = None
```

### Crash-Safe Logging Strategy

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        CRASH-SAFE LOGGING FLOW                               │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  Log Entry Created                                                           │
│       │                                                                      │
│       ▼                                                                      │
│  ┌─────────────────┐                                                        │
│  │  QueueHandler   │ ◄── Non-blocking, adds to queue                        │
│  └────────┬────────┘                                                        │
│           │                                                                  │
│           ▼                                                                  │
│  ┌─────────────────┐                                                        │
│  │  QueueListener  │ ◄── Background thread processes queue                  │
│  └────────┬────────┘                                                        │
│           │                                                                  │
│           ▼                                                                  │
│  ┌─────────────────────────┐                                                │
│  │  CrashSafeFileHandler   │                                                │
│  │  ┌───────────────────┐  │                                                │
│  │  │ Write to file     │  │                                                │
│  │  └─────────┬─────────┘  │                                                │
│  │            │            │                                                │
│  │            ▼            │                                                │
│  │  ┌───────────────────┐  │                                                │
│  │  │ Level >= INFO?    │──┼──► YES: Immediate flush() to disk              │
│  │  │ or ERROR/CRITICAL │  │                                                │
│  │  └───────────────────┘  │                                                │
│  └─────────────────────────┘                                                │
│                                                                              │
│  Signal Received (SIGTERM/SIGINT)                                           │
│       │                                                                      │
│       ▼                                                                      │
│  ┌─────────────────┐                                                        │
│  │ Signal Handler  │ ◄── Registered at startup                              │
│  └────────┬────────┘                                                        │
│           │                                                                  │
│           ▼                                                                  │
│  ┌─────────────────┐                                                        │
│  │   shutdown()    │ ◄── Stops listener, flushes, closes handler            │
│  └─────────────────┘                                                        │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

**Design Decision**: The logging system uses a multi-layered approach to prevent log loss:
1. **Immediate flush for critical logs**: ERROR and CRITICAL level logs are flushed immediately to disk
2. **Configurable flush level**: INFO and above are flushed immediately by default
3. **Signal handlers**: SIGTERM and SIGINT trigger graceful shutdown with log flushing
4. **atexit registration**: Fallback cleanup for normal Python exit
5. **Queue-based async**: Non-blocking for application performance while maintaining durability

### Logs Download Endpoint

```python
# src/kyc_api/app/flask/blueprints/maintenance_bp.py
from flask import Blueprint, send_file, request
from kyc_api.infrastructure.logging import FileLoggingService, get_logger

logger = get_logger(__name__)
maintenance_bp = Blueprint("maintenance", __name__)

@maintenance_bp.route("/getLogs", methods=["GET"])
def download_logs():
    """
    Download application logs as ZIP archive.
    
    Returns:
        ZIP file containing all log files
    
    Validates: Requirement 6.11
    """
    logger.info(
        "Log download requested",
        extra={"remote_addr": request.remote_addr}
    )
    
    file_logging = FileLoggingService()
    zip_path = file_logging.download_logs_as_zip()
    
    logger.info(
        "Sending log archive",
        extra={"remote_addr": request.remote_addr, "zip_path": str(zip_path)}
    )
    
    return send_file(
        zip_path,
        as_attachment=True,
        download_name="logs.zip",
        mimetype="application/zip"
    )
```

### Logging Configuration

```python
# Additional settings for file logging
class Settings(BaseSettings):
    # ... existing settings ...
    
    # Logging - File Persistence (Requirements 6.9, 6.10)
    log_folder: str = Field("logs", env="LOG_FOLDER")
    log_retention_days: int = Field(30, env="LOG_RETENTION_DAYS")
    temp_folder: str = Field("/tmp", env="TEMP_FOLDER")
```

**Design Decision**: Logs are written asynchronously via a queue to prevent blocking request processing. The `TimedRotatingFileHandler` rotates logs at midnight and retains them for a configurable number of days (default 30). The `/getLogs` endpoint zips all log files for easy download, preserving the existing functionality while adding structured JSON formatting.

### Distributed Tracing

To support distributed tracing across components (Requirements 7.5, 7.6):

```python
import uuid
from contextvars import copy_context
from typing import Optional, Callable, Any
from dataclasses import dataclass
from functools import wraps

@dataclass
class TraceContext:
    """Context for distributed tracing."""
    trace_id: str
    span_id: str
    parent_span_id: Optional[str] = None
    
    @classmethod
    def create_root(cls) -> 'TraceContext':
        """Create a new root trace context."""
        return cls(
            trace_id=str(uuid.uuid4()),
            span_id=str(uuid.uuid4())[:16],
            parent_span_id=None
        )
    
    def create_child(self) -> 'TraceContext':
        """Create a child span context."""
        return TraceContext(
            trace_id=self.trace_id,
            span_id=str(uuid.uuid4())[:16],
            parent_span_id=self.span_id
        )

class DistributedTracer:
    """Distributed tracing support for cross-component correlation."""
    
    TRACE_HEADER = "X-Trace-ID"
    SPAN_HEADER = "X-Span-ID"
    PARENT_SPAN_HEADER = "X-Parent-Span-ID"
    
    @staticmethod
    def extract_from_headers(headers: dict) -> Optional[TraceContext]:
        """Extract trace context from HTTP headers."""
        trace_id = headers.get(DistributedTracer.TRACE_HEADER)
        if not trace_id:
            return None
        
        return TraceContext(
            trace_id=trace_id,
            span_id=headers.get(DistributedTracer.SPAN_HEADER, str(uuid.uuid4())[:16]),
            parent_span_id=headers.get(DistributedTracer.PARENT_SPAN_HEADER)
        )
    
    @staticmethod
    def inject_to_headers(context: TraceContext, headers: dict) -> dict:
        """Inject trace context into HTTP headers for outgoing requests."""
        headers[DistributedTracer.TRACE_HEADER] = context.trace_id
        headers[DistributedTracer.SPAN_HEADER] = context.span_id
        if context.parent_span_id:
            headers[DistributedTracer.PARENT_SPAN_HEADER] = context.parent_span_id
        return headers
    
    @staticmethod
    def set_context(context: TraceContext) -> None:
        """Set trace context in context variables."""
        trace_id_var.set(context.trace_id)
        span_id_var.set(context.span_id)
        correlation_id_var.set(context.trace_id)  # Use trace_id as correlation_id

def traced(operation_name: str):
    """Decorator to add tracing to a function."""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            logger = get_logger(func.__module__)
            
            # Create child span if trace context exists
            current_trace = trace_id_var.get()
            if current_trace:
                child_span = str(uuid.uuid4())[:16]
                parent_span = span_id_var.get()
                span_id_var.set(child_span)
            
            logger.info(f"Starting {operation_name}", extra={
                "operation": operation_name,
                "event": "span_start"
            })
            
            try:
                result = func(*args, **kwargs)
                logger.info(f"Completed {operation_name}", extra={
                    "operation": operation_name,
                    "event": "span_end",
                    "status": "success"
                })
                return result
            except Exception as e:
                logger.error(f"Failed {operation_name}", extra={
                    "operation": operation_name,
                    "event": "span_end",
                    "status": "error",
                    "error": str(e)
                })
                raise
            finally:
                # Restore parent span
                if current_trace and parent_span:
                    span_id_var.set(parent_span)
        
        return wrapper
    return decorator
```

### Error Handling

```python
from enum import Enum
from dataclasses import dataclass
from typing import Optional

class ErrorCategory(Enum):
    CLIENT_ERROR = "client_error"
    SERVER_ERROR = "server_error"
    TRANSIENT_ERROR = "transient_error"

class ErrorCode(Enum):
    # Client errors
    INVALID_IMAGE = "E001"
    INVALID_DOCUMENT_TYPE = "E002"
    VALIDATION_FAILED = "E003"
    
    # Server errors
    MODEL_INFERENCE_FAILED = "E100"
    OCR_SERVICE_FAILED = "E101"
    FACE_MATCHING_FAILED = "E102"
    
    # Transient errors
    EXTERNAL_SERVICE_TIMEOUT = "E200"
    RATE_LIMITED = "E201"

@dataclass
class AppError(Exception):
    """Base application error with taxonomy."""
    code: ErrorCode
    category: ErrorCategory
    message: str
    internal_message: Optional[str] = None
    
    def to_response(self) -> dict:
        """Convert to client-safe response."""
        return {
            "status": -1,
            "code": self.code.value,
            "message": self.message
        }

class ErrorHandler:
    """Centralized error handler with fault isolation."""
    
    @staticmethod
    def handle(error: Exception, logger: logging.Logger) -> dict:
        if isinstance(error, AppError):
            logger.error(
                f"Application error: {error.code.value}",
                extra={"internal_message": error.internal_message}
            )
            return error.to_response()
        
        # Unknown errors - log full details, return generic message
        logger.exception("Unexpected error occurred")
        return {
            "status": -1,
            "code": "E999",
            "message": "An unexpected error occurred"
        }
```

### Configuration Management

```python
from pydantic import BaseSettings, Field, validator
from typing import Optional
from functools import lru_cache

class Settings(BaseSettings):
    """Centralized configuration with environment overrides and secure defaults."""
    
    # Environment
    environment: str = Field("development", env="ENVIRONMENT")
    debug: bool = Field(False, env="DEBUG")  # Secure default: disabled (Requirement 14.5)
    
    # Server
    host: str = Field("0.0.0.0", env="HOST")
    port: int = Field(5000, env="PORT")
    workers: int = Field(2, env="WORKERS")
    threads: int = Field(6, env="THREADS")
    
    # Model paths
    aadhaar_front_weights: str = Field("weights/best.pt", env="AADHAAR_FRONT_WEIGHTS")
    aadhaar_back_weights: str = Field("weights/best2.pt", env="AADHAAR_BACK_WEIGHTS")
    pan_weights: str = Field("weights/best3.pt", env="PAN_WEIGHTS")
    segmentation_weights: str = Field("weights/segementation_weights.pt", env="SEGMENTATION_WEIGHTS")
    classification_weights: str = Field("weights/classification.pt", env="CLASSIFICATION_WEIGHTS")
    
    # External services
    gcp_credentials_path: Optional[str] = Field(None, env="GOOGLE_APPLICATION_CREDENTIALS")
    aws_region: str = Field("ap-south-1", env="AWS_REGION")
    
    # Logging
    log_level: str = Field("INFO", env="LOG_LEVEL")
    log_format: str = Field("json", env="LOG_FORMAT")
    
    # Performance
    request_timeout: int = Field(60, env="REQUEST_TIMEOUT")
    model_inference_timeout: int = Field(30, env="MODEL_INFERENCE_TIMEOUT")
    
    # Security - Secure defaults (Requirement 14.5)
    rate_limit_requests_per_minute: int = Field(60, env="RATE_LIMIT_RPM")
    max_image_size_mb: int = Field(10, env="MAX_IMAGE_SIZE_MB")
    max_request_size_mb: int = Field(15, env="MAX_REQUEST_SIZE_MB")
    enable_cors: bool = Field(False, env="ENABLE_CORS")  # Secure default: disabled
    allowed_origins: str = Field("", env="ALLOWED_ORIGINS")  # Empty by default
    
    # Resource Protection (Requirement 14.3)
    max_concurrent_requests: int = Field(100, env="MAX_CONCURRENT_REQUESTS")
    request_queue_size: int = Field(50, env="REQUEST_QUEUE_SIZE")
    memory_limit_mb: int = Field(4096, env="MEMORY_LIMIT_MB")
    
    @validator("environment")
    def validate_environment(cls, v):
        allowed = {"development", "staging", "production"}
        if v not in allowed:
            raise ValueError(f"environment must be one of {allowed}")
        return v
    
    @validator("log_level")
    def validate_log_level(cls, v):
        allowed = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        if v.upper() not in allowed:
            raise ValueError(f"log_level must be one of {allowed}")
        return v.upper()
    
    class Config:
        env_file = ".env"
        case_sensitive = False

@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
```

### Secure Defaults Strategy

To address Requirement 14.5 (secure defaults for all configurations), the following principles are applied:

| Configuration | Secure Default | Rationale |
|--------------|----------------|-----------|
| `debug` | `False` | Prevents exposure of stack traces and debug info |
| `enable_cors` | `False` | Prevents cross-origin requests by default |
| `allowed_origins` | `""` (empty) | No origins allowed until explicitly configured |
| `rate_limit_requests_per_minute` | `60` | Prevents abuse while allowing normal usage |
| `max_image_size_mb` | `10` | Prevents memory exhaustion from large uploads |
| `max_request_size_mb` | `15` | Limits total request payload size |
| `max_concurrent_requests` | `100` | Prevents resource exhaustion under load |

**Design Decision**: All security-sensitive configurations default to the most restrictive option. This follows the principle of "secure by default" - the system is protected out of the box, and administrators must explicitly enable less secure options when needed.

### Dependency Compatibility Validation

To ensure dependency compatibility before accepting changes (Requirement 1.5), the build system includes validation:

```python
# scripts/validate_dependencies.py
"""Validate dependency compatibility before updates."""
import subprocess
import sys
from typing import List, Tuple

def check_dependency_compatibility() -> Tuple[bool, List[str]]:
    """Run Poetry's dependency resolver to check compatibility."""
    errors = []
    
    # Check if poetry.lock is in sync with pyproject.toml
    result = subprocess.run(
        ["poetry", "check", "--lock"],
        capture_output=True,
        text=True
    )
    if result.returncode != 0:
        errors.append(f"Lock file out of sync: {result.stderr}")
    
    # Dry-run install to verify all dependencies resolve
    result = subprocess.run(
        ["poetry", "install", "--dry-run"],
        capture_output=True,
        text=True
    )
    if result.returncode != 0:
        errors.append(f"Dependency resolution failed: {result.stderr}")
    
    # Check for conflicting versions
    result = subprocess.run(
        ["poetry", "show", "--tree"],
        capture_output=True,
        text=True
    )
    if "conflict" in result.stdout.lower():
        errors.append("Dependency conflicts detected in tree")
    
    return len(errors) == 0, errors

if __name__ == "__main__":
    success, errors = check_dependency_compatibility()
    if not success:
        print("Dependency validation failed:")
        for e in errors:
            print(f"  - {e}")
        sys.exit(1)
    print("All dependency checks passed")
```

### Pre-commit Hook for Dependency Validation

To automatically validate dependencies before commits:

```yaml
# .pre-commit-config.yaml (dependency validation section)
repos:
  - repo: local
    hooks:
      - id: validate-dependencies
        name: Validate Poetry Dependencies
        entry: python scripts/validate_dependencies.py
        language: python
        pass_filenames: false
        files: ^(pyproject\.toml|poetry\.lock)$
```

**Design Decision**: Dependency validation runs as a pre-commit hook and in CI to catch compatibility issues early. This prevents broken builds from reaching the main branch and ensures all developers work with consistent, compatible dependencies.
```

## Concurrency and Execution Model

To address Requirement 3.7 (defining concurrency and execution model for each environment), the system implements environment-specific configurations:

### Environment Execution Models

| Environment | Execution Model | Concurrency | Workers | Threads per Worker |
|-------------|-----------------|-------------|---------|-------------------|
| Local (Dev) | Flask Dev Server | Single-threaded | 1 | 1 |
| Docker | Gunicorn + Gevent | Multi-process | 2-4 | 6 per worker |
| Lambda | Single invocation | Container reuse | 1 | N/A (async) |

### Local Development Configuration

```python
# Local development - single-threaded for debugging
if __name__ == "__main__":
    app = create_app()
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True,
        use_reloader=True,
        threaded=False  # Single-threaded for easier debugging
    )
```

### Docker/Gunicorn Configuration

```python
# gunicorn.conf.py
import multiprocessing

# Worker configuration (Requirement 3.5)
workers = int(os.getenv("WORKERS", min(multiprocessing.cpu_count(), 4)))
threads = int(os.getenv("THREADS", 6))
worker_class = "gthread"

# Timeouts
timeout = int(os.getenv("REQUEST_TIMEOUT", 60))
graceful_timeout = 30
keepalive = 5

# Server socket
bind = f"{os.getenv('HOST', '0.0.0.0')}:{os.getenv('PORT', 5000)}"

# Logging
accesslog = "-"
errorlog = "-"
loglevel = os.getenv("LOG_LEVEL", "info").lower()

# Process naming
proc_name = "kyc-api"

# Hooks for singleton initialization
def on_starting(server):
    """Initialize singletons before forking workers."""
    from kyc_api.infrastructure.ml import ModelRegistry
    ModelRegistry().initialize(get_settings())

def post_fork(server, worker):
    """Per-worker initialization after fork."""
    import gc
    gc.collect()
```

### Lambda Execution Model

```python
# Lambda uses container reuse for warm starts (Requirement 3.10)
# Models are loaded once per container lifecycle

_app = None
_handler = None

def get_handler():
    """Lazy initialization for Lambda container reuse."""
    global _app, _handler
    if _handler is None:
        _app = create_app()
        _handler = Mangum(_app, lifespan="off")
    return _handler

def lambda_handler(event, context):
    """Entry point - reuses handler across warm invocations."""
    return get_handler()(event, context)
```

**Design Decision**: Each environment has a tailored execution model optimized for its constraints. Local development prioritizes debuggability, Docker prioritizes throughput with multiple workers, and Lambda prioritizes cold start time through container reuse.

### Health Check Endpoints

```python
from dataclasses import dataclass
from typing import Dict, List
from enum import Enum

class HealthStatus(Enum):
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    DEGRADED = "degraded"

@dataclass
class ComponentHealth:
    name: str
    status: HealthStatus
    message: str = ""

@dataclass
class HealthCheckResult:
    status: HealthStatus
    components: List[ComponentHealth]
    startup_time_ms: float
    memory_usage_mb: float

class HealthChecker:
    """Startup validation and health checks."""
    
    def __init__(
        self,
        model_registry: ModelRegistry,
        text_extractor: TextExtractorService,
        settings: Settings
    ):
        self._model_registry = model_registry
        self._text_extractor = text_extractor
        self._settings = settings
        self._startup_time_ms: float = 0
    
    def check_liveness(self) -> dict:
        """Simple liveness check - is the process running?"""
        return {"status": "alive"}
    
    def check_readiness(self) -> HealthCheckResult:
        """Full readiness check - are all components ready?"""
        components = []
        
        # Check model registry
        if self._model_registry.is_ready():
            components.append(ComponentHealth("models", HealthStatus.HEALTHY))
        else:
            components.append(ComponentHealth("models", HealthStatus.UNHEALTHY, "Models not loaded"))
        
        # Check text extractor
        # ... additional checks
        
        overall = HealthStatus.HEALTHY
        if any(c.status == HealthStatus.UNHEALTHY for c in components):
            overall = HealthStatus.UNHEALTHY
        elif any(c.status == HealthStatus.DEGRADED for c in components):
            overall = HealthStatus.DEGRADED
        
        return HealthCheckResult(
            status=overall,
            components=components,
            startup_time_ms=self._startup_time_ms,
            memory_usage_mb=self._get_memory_usage()
        )
    
    def _get_memory_usage(self) -> float:
        import psutil
        process = psutil.Process()
        return process.memory_info().rss / 1024 / 1024
```

## Data Models

### OpenAPI-Generated Models

The system will use OpenAPI specification to generate request/response models:

```yaml
# openapi/kyc-api.yaml (excerpt)
openapi: 3.0.3
info:
  title: KYC API
  version: 2.0.0

components:
  schemas:
    AadhaarFrontRequest:
      type: object
      required:
        - image
      properties:
        image:
          type: string
          description: Base64 encoded image or URL
        classification:
          type: boolean
          default: true
        segmentation:
          type: boolean
          default: true
    
    AadhaarFrontResponse:
      type: object
      properties:
        status:
          type: integer
        message:
          type: string
        data:
          $ref: '#/components/schemas/AadhaarFrontData'
    
    AadhaarFrontData:
      type: object
      properties:
        idType:
          type: string
        confidence:
          type: number
        validated:
          type: boolean
        details:
          $ref: '#/components/schemas/AadhaarFrontDetails'
    
    AadhaarFrontDetails:
      type: object
      properties:
        name:
          $ref: '#/components/schemas/FieldWithConfidence'
        gender:
          $ref: '#/components/schemas/FieldWithConfidence'
        DOB:
          $ref: '#/components/schemas/FieldWithConfidence'
        aadhaarNumber:
          $ref: '#/components/schemas/AadhaarNumberField'
        photo:
          $ref: '#/components/schemas/PhotoField'
    
    FieldWithConfidence:
      type: object
      properties:
        text:
          type: string
        confidence:
          type: number
    
    AadhaarNumberField:
      allOf:
        - $ref: '#/components/schemas/FieldWithConfidence'
        - type: object
          properties:
            isVerified:
              type: boolean
    
    ErrorResponse:
      type: object
      properties:
        status:
          type: integer
        code:
          type: string
        message:
          type: string
```

### Domain Entities

```python
from dataclasses import dataclass
from typing import Optional
from datetime import date

@dataclass(frozen=True)
class AadhaarNumber:
    """Value object for Aadhaar number with validation."""
    value: str
    
    def __post_init__(self):
        if not self._is_valid():
            raise ValueError(f"Invalid Aadhaar number: {self.value}")
    
    def _is_valid(self) -> bool:
        """Validate using Verhoeff checksum."""
        clean = self.value.replace(" ", "").replace("-", "")
        if len(clean) != 12 or not clean.isdigit():
            return False
        if not 1 <= int(clean[0]) <= 9:
            return False
        return self._verhoeff_checksum(clean)
    
    @staticmethod
    def _verhoeff_checksum(number: str) -> bool:
        # Verhoeff algorithm implementation
        d = [[0,1,2,3,4,5,6,7,8,9], ...]  # multiplication table
        p = [[0,1,2,3,4,5,6,7,8,9], ...]  # permutation table
        inv = [0,4,3,2,1,5,6,7,8,9]
        c = 0
        for i, digit in enumerate(reversed(number)):
            c = d[c][p[i % 8][int(digit)]]
        return c == 0
    
    @property
    def masked(self) -> str:
        """Return masked version (XXXX-XXXX-1234)."""
        clean = self.value.replace(" ", "").replace("-", "")
        return f"XXXX-XXXX-{clean[-4:]}"

@dataclass
class AadhaarFrontEntity:
    """Domain entity for Aadhaar front extraction."""
    name: str
    gender: str
    date_of_birth: Optional[date]
    aadhaar_number: AadhaarNumber
    vid: Optional[str]
    issue_date: Optional[str]
    photo_base64: Optional[str]
    confidence: float
    validated: bool

@dataclass
class Address:
    """Value object for address."""
    full_address: str
    pincode: str
    state: str
    district: str
    city: Optional[str] = None
    
    def __post_init__(self):
        if self.pincode and not self._is_valid_pincode():
            raise ValueError(f"Invalid pincode: {self.pincode}")
    
    def _is_valid_pincode(self) -> bool:
        return len(self.pincode) == 6 and self.pincode.isdigit()

@dataclass
class PANNumber:
    """Value object for PAN number with validation."""
    value: str
    
    def __post_init__(self):
        if not self._is_valid():
            raise ValueError(f"Invalid PAN number: {self.value}")
    
    def _is_valid(self) -> bool:
        import re
        pattern = r'^[A-Z]{5}[0-9]{4}[A-Z]$'
        return bool(re.match(pattern, self.value.upper()))
```

### Metrics Data Models

```python
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Optional

@dataclass
class RequestMetrics:
    """Metrics for a single request."""
    request_id: str
    endpoint: str
    method: str
    status_code: int
    latency_ms: float
    memory_before_mb: float
    memory_after_mb: float
    model_inference_ms: Optional[float] = None
    ocr_time_ms: Optional[float] = None
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()

@dataclass
class ModelMetrics:
    """Metrics for ML model inference."""
    model_name: str
    inference_time_ms: float
    input_size: tuple
    detections_count: int
    memory_used_mb: float
```



## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

Based on the prework analysis of acceptance criteria, the following correctness properties have been identified for property-based testing:

### Property 1: Singleton Instance Identity

*For any* singleton class (ModelRegistry, TextExtractorService, AddressLookupService), multiple calls to obtain an instance SHALL return the exact same object instance (identity equality).

**Validates: Requirements 5.1, 5.2, 5.3, 5.5**

### Property 2: Import Boundary Enforcement

*For any* Python file in the domain layer, it SHALL NOT contain imports from the infrastructure or app layers. *For any* file in the application layer, it SHALL NOT contain imports from the app layer.

**Validates: Requirements 4.2, 4.3, 4.6, 4.7**

### Property 3: Structured Log Completeness

*For any* log entry emitted by the system, it SHALL contain all required fields: request-id, thread-id, client-id, log-level, file-location, line-number, and timestamp in ISO format, and SHALL be valid JSON.

**Validates: Requirements 6.1, 6.2, 6.3, 6.4, 6.5, 6.6, 6.8**

### Property 4: Correlation ID Propagation

*For any* set of operations sharing a correlation context, all log entries and traces SHALL contain the same correlation-id value.

**Validates: Requirements 6.7, 7.6**

### Property 4a: Log Persistence on Termination

*For any* termination signal (SIGTERM, SIGINT) received by the application, all pending log entries in the queue SHALL be flushed to disk before the process exits.

**Validates: Requirements 6.13, 6.14, 6.15**

### Property 4b: Critical Log Immediate Persistence

*For any* log entry at ERROR or CRITICAL level, the entry SHALL be written to disk immediately (within the same call) without waiting for buffer flush.

**Validates: Requirements 6.16**

### Property 5: Error Response Sanitization

*For any* error that occurs in the ML or infrastructure layer, the client-facing error response SHALL NOT contain internal implementation details, stack traces, or sensitive information.

**Validates: Requirements 8.2, 8.3, 14.4**

### Property 6: Error Internal Logging

*For any* error that occurs, the internal log entry SHALL contain the full error context including stack trace, input parameters, and component information.

**Validates: Requirements 8.4**

### Property 7: Error Response Schema Conformance

*For any* error response returned to clients, it SHALL conform to the standardized error response schema with status, code, and message fields.

**Validates: Requirements 8.5**

### Property 8: Request Schema Validation

*For any* incoming API request that does not conform to the defined schema, the Schema_Validator SHALL reject it with a descriptive error message identifying the validation failure.

**Validates: Requirements 9.1, 9.3**

### Property 9: Response Schema Conformance

*For any* successful API response, it SHALL conform to the defined response schema for that endpoint.

**Validates: Requirements 9.2**

### Property 10: Configuration Default Fallback

*For any* configuration value that is not explicitly set, the Configuration_System SHALL return the defined default value without raising an error.

**Validates: Requirements 12.4**

### Property 11: Configuration Validation at Startup

*For any* invalid configuration (missing required values, invalid types, out-of-range values), the application startup SHALL fail with a descriptive error message.

**Validates: Requirements 12.5**

### Property 12: Secrets Masking in Logs

*For any* log entry or error message that would contain configuration values, sensitive values (API keys, credentials, secrets) SHALL be masked or redacted.

**Validates: Requirements 12.6**

### Property 13: Input Sanitization

*For any* input containing potentially malicious content (SQL injection patterns, script tags, path traversal), the System SHALL sanitize or reject the input before processing.

**Validates: Requirements 14.2**

### Property 14: Rate Limiting Enforcement

*For any* client that exceeds the configured rate limit, subsequent requests within the rate limit window SHALL be rejected with an appropriate error response.

**Validates: Requirements 14.6**

### Property 15: Memory Cleanup After Request

*For any* completed request, the memory allocated for request-scoped resources (images, tensors, intermediate results) SHALL be released, and memory usage SHALL return to within a threshold of pre-request levels.

**Validates: Requirements 3.8, 18.1, 18.2, 18.3**

### Property 16: Memory Usage Logging

*For any* request processed by the system, the memory usage before and after processing SHALL be logged.

**Validates: Requirements 18.6**

### Property 17: Startup Validation Completeness

*For any* application startup, the system SHALL validate: ML models are loaded, singleton services are initialized, configuration is valid, and external service connectivity is verified.

**Validates: Requirements 19.1, 19.2, 19.3, 19.4**

### Property 18: Startup Fail-Fast Behavior

*For any* startup validation failure, the application SHALL terminate immediately with a descriptive error message identifying the failed component.

**Validates: Requirements 19.5**

### Property 19: Readiness Check Accuracy

*For any* call to the readiness endpoint, the response SHALL accurately reflect whether ML models are loaded and singleton services are operational.

**Validates: Requirements 19.8, 19.9**

### Property 20: Latency Threshold Compliance

*For any* API request under normal load, the total latency SHALL not exceed the configured baseline threshold.

**Validates: Requirements 2.8**

### Property 21: Memory Threshold Compliance

*For any* API request, the peak memory usage SHALL not exceed the configured baseline threshold.

**Validates: Requirements 2.7**

### Property 22: Metrics Emission Completeness

*For any* completed request, the system SHALL emit metrics including: endpoint, status code, latency, and memory usage.

**Validates: Requirements 7.1, 7.2, 7.3, 7.4**

### Property 23: Model Inference Time Separation

*For any* request involving ML inference, the metrics SHALL separately record model inference time and total request time.

**Validates: Requirements 10.5**

### Property 24: Dependency Vulnerability Scanning

*For any* CI pipeline execution, the system SHALL scan all dependencies for known vulnerabilities and fail the build if critical vulnerabilities are detected.

**Validates: Requirements 14.1**

### Property 25: Type Hint Coverage

*For any* Python file in the src directory, it SHALL include type hints for all function parameters and return values.

**Validates: Requirements 9.4**

### Property 26: Coverage Threshold Enforcement

*For any* CI pipeline execution, the test coverage SHALL meet or exceed the configured minimum threshold.

**Validates: Requirements 11.6**

### Property 27: Poetry Lock File Consistency

*For any* dependency installation, the installed versions SHALL exactly match those specified in poetry.lock.

**Validates: Requirements 1.2, 1.4**

### Property 28: OpenAPI Model Generation

*For any* update to the OpenAPI specification, the build system SHALL regenerate Python data models that include validation logic based on schema constraints.

**Validates: Requirements 17.4, 17.6, 17.7**

### Property 29: Singleton Resource Cleanup

*For any* singleton service (ModelRegistry, TextExtractorService, AddressLookupService), when the application shuts down, the service SHALL properly release all held resources (thread pools, model memory, connections).

**Validates: Requirements 5.6**

### Property 30: Distributed Trace Propagation

*For any* request that spans multiple components, the trace-id SHALL be propagated to all downstream calls and appear in all related log entries.

**Validates: Requirements 7.5, 7.6**

### Property 31: Resource Protection Under Load

*For any* period of high concurrent requests exceeding the configured limit, the system SHALL reject excess requests with appropriate error responses rather than degrading or crashing.

**Validates: Requirements 14.3**

### Property 32: Secure Configuration Defaults

*For any* security-sensitive configuration option (CORS, debug mode, rate limits), the default value SHALL be the most restrictive/secure option.

**Validates: Requirements 14.5**

### Property 33: Model Initialization Strategy

*For any* deployment environment (Local, Docker, Lambda), ML models SHALL be loaded exactly once at application startup and reused across all requests.

**Validates: Requirements 3.4, 3.9, 13.3**

## Error Handling

### Error Taxonomy

```
AppError (Base)
├── ClientError (4xx)
│   ├── InvalidImageError (E001) - Image cannot be decoded or is invalid format
│   ├── InvalidDocumentTypeError (E002) - Document type doesn't match expected
│   ├── ValidationError (E003) - Request validation failed
│   └── RateLimitError (E004) - Rate limit exceeded
├── ServerError (5xx)
│   ├── ModelInferenceError (E100) - ML model inference failed
│   ├── OCRServiceError (E101) - OCR service unavailable or failed
│   ├── FaceMatchingError (E102) - Face matching service failed
│   └── ConfigurationError (E103) - Invalid configuration
└── TransientError (Retryable)
    ├── ExternalServiceTimeoutError (E200) - External service timed out
    ├── ResourceExhaustedError (E201) - Memory or compute exhausted
    └── ConcurrencyError (E202) - Thread pool exhausted
```

### Error Handling Flow

```mermaid
sequenceDiagram
    participant Client
    participant Middleware
    participant UseCase
    participant Infrastructure
    participant Logger

    Client->>Middleware: Request
    Middleware->>UseCase: Execute
    UseCase->>Infrastructure: Call Service
    
    alt Success
        Infrastructure-->>UseCase: Result
        UseCase-->>Middleware: Response
        Middleware-->>Client: 200 OK
    else AppError
        Infrastructure-->>UseCase: AppError
        UseCase-->>Middleware: AppError
        Middleware->>Logger: Log full context
        Middleware-->>Client: Sanitized error response
    else Unexpected Error
        Infrastructure-->>UseCase: Exception
        UseCase-->>Middleware: Exception
        Middleware->>Logger: Log exception with stack trace
        Middleware-->>Client: Generic error (E999)
    end
```

### Fault Isolation Boundaries

1. **ML Layer Boundary**: Errors in YOLO inference are caught and converted to `ModelInferenceError`
2. **OCR Service Boundary**: GCP Vision/AWS Textract errors are caught and converted to `OCRServiceError`
3. **External API Boundary**: Pincode lookup errors are caught and converted to `ExternalServiceTimeoutError`
4. **Validation Boundary**: Schema validation errors are caught at middleware level

## Documentation Strategy

### Documentation Updates Plan

To address Requirement 16 (Documentation Updates), the following documentation structure will be maintained:

#### README.md Updates

```markdown
# KYC-API

AI/ML-powered KYC document verification API.

## Quick Start

### Prerequisites
- Python 3.10+
- Poetry 1.5+
- Docker (optional)

### Local Development
```bash
# Install dependencies
poetry install

# Run development server
poetry run flask run --reload

# Run tests
poetry run pytest
```

### Docker Deployment
```bash
docker-compose up --build
```

### AWS Lambda Deployment
```bash
cd infra
cdk deploy
```

## Project Structure

```
kyc-api/
├── src/kyc_api/          # Application code
│   ├── domain/           # Business logic
│   ├── application/      # Use cases
│   ├── infrastructure/   # External integrations
│   └── app/              # HTTP handlers
├── tests/                # Test suites
├── infra/                # CDK infrastructure
└── training/             # ML training code
```

## API Documentation

See [OpenAPI Specification](./openapi/kyc-api.yaml)

## Configuration

See [Configuration Guide](./docs/configuration.md)
```

#### Documentation Directory Structure

```
docs/
├── architecture.md           # Architecture overview and decisions
├── configuration.md          # Configuration reference
├── deployment/
│   ├── local.md             # Local development setup
│   ├── docker.md            # Docker deployment guide
│   └── lambda.md            # AWS Lambda deployment guide
├── api/
│   ├── endpoints.md         # API endpoint reference
│   └── schemas.md           # Request/response schemas
├── development/
│   ├── setup.md             # Developer setup guide
│   ├── testing.md           # Testing guide
│   └── contributing.md      # Contribution guidelines
└── operations/
    ├── monitoring.md        # Monitoring and observability
    ├── troubleshooting.md   # Common issues and solutions
    └── runbook.md           # Operational runbook
```

#### API Documentation Generation

```python
# scripts/generate_docs.py
"""Generate API documentation from OpenAPI spec."""
from pathlib import Path
import yaml

def generate_markdown_docs(openapi_path: Path, output_dir: Path) -> None:
    """Generate markdown documentation from OpenAPI spec."""
    with open(openapi_path) as f:
        spec = yaml.safe_load(f)
    
    # Generate endpoint documentation
    endpoints_md = ["# API Endpoints\n"]
    for path, methods in spec.get("paths", {}).items():
        for method, details in methods.items():
            endpoints_md.append(f"## {method.upper()} {path}\n")
            endpoints_md.append(f"{details.get('summary', '')}\n")
            # ... generate request/response examples
    
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "endpoints.md").write_text("\n".join(endpoints_md))
```

## Testing Strategy

### Dual Testing Approach

The testing strategy employs both unit tests and property-based tests as complementary approaches:

- **Unit Tests**: Verify specific examples, edge cases, and integration points
- **Property-Based Tests**: Verify universal properties across generated inputs

### Property-Based Testing Framework

**Framework**: `hypothesis` (Python)

**Configuration**:
```python
from hypothesis import settings, Phase

# Default settings for property tests
settings.register_profile(
    "ci",
    max_examples=100,
    phases=[Phase.generate, Phase.target, Phase.shrink],
    deadline=None
)

settings.register_profile(
    "dev",
    max_examples=20,
    phases=[Phase.generate],
    deadline=5000
)
```

### Test Organization

```
tests/
├── unit/
│   ├── domain/
│   │   ├── test_aadhaar_validator.py
│   │   ├── test_pan_validator.py
│   │   └── test_address.py
│   ├── application/
│   │   └── test_use_cases.py
│   └── infrastructure/
│       ├── test_model_registry.py
│       └── test_text_extractor.py
├── integration/
│   ├── test_api_endpoints.py
│   └── test_external_services.py
└── property/
    ├── test_singleton_properties.py
    ├── test_logging_properties.py
    ├── test_error_handling_properties.py
    ├── test_schema_validation_properties.py
    ├── test_memory_properties.py
    ├── test_startup_properties.py
    ├── test_resource_protection_properties.py
    └── test_tracing_properties.py
```

### Coverage Reports

To generate and enforce coverage thresholds (Requirement 11.4, 11.6):

```python
# pyproject.toml coverage configuration
[tool.coverage.run]
source = ["src/kyc_api"]
branch = true
omit = [
    "*/tests/*",
    "*/__init__.py",
]

[tool.coverage.report]
exclude_lines = [
    "pragma: no cover",
    "def __repr__",
    "raise NotImplementedError",
    "if TYPE_CHECKING:",
]
fail_under = 80
show_missing = true

[tool.coverage.html]
directory = "htmlcov"

[tool.coverage.xml]
output = "coverage.xml"
```

```bash
# Generate coverage reports
poetry run pytest tests/ --cov=src/kyc_api --cov-report=html --cov-report=xml --cov-report=term-missing

# Check coverage threshold
poetry run coverage report --fail-under=80
```

### Type Checking Configuration

To enforce type hints throughout the codebase (Requirements 9.4, 9.6):

```toml
# pyproject.toml mypy configuration
[tool.mypy]
python_version = "3.10"
strict = true
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true
disallow_incomplete_defs = true
check_untyped_defs = true
disallow_untyped_decorators = true
no_implicit_optional = true
warn_redundant_casts = true
warn_unused_ignores = true
warn_no_return = true
follow_imports = "normal"
ignore_missing_imports = false

[[tool.mypy.overrides]]
module = [
    "ultralytics.*",
    "deepface.*",
    "cv2.*",
]
ignore_missing_imports = true
```

### Property Test Examples

```python
# tests/property/test_singleton_properties.py
from hypothesis import given, strategies as st
import threading

class TestSingletonProperties:
    """
    Feature: project-modernization
    Property 1: Singleton Instance Identity
    """
    
    @given(st.integers(min_value=2, max_value=10))
    def test_model_registry_singleton_identity(self, num_accesses: int):
        """
        For any number of accesses to ModelRegistry,
        all should return the same instance.
        """
        instances = [ModelRegistry() for _ in range(num_accesses)]
        assert all(inst is instances[0] for inst in instances)
    
    @given(st.integers(min_value=2, max_value=5))
    def test_singleton_thread_safety(self, num_threads: int):
        """
        For any number of concurrent threads accessing a singleton,
        all should receive the same instance.
        """
        instances = []
        
        def get_instance():
            instances.append(ModelRegistry())
        
        threads = [threading.Thread(target=get_instance) for _ in range(num_threads)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        
        assert all(inst is instances[0] for inst in instances)
```

```python
# tests/property/test_error_handling_properties.py
from hypothesis import given, strategies as st

class TestErrorHandlingProperties:
    """
    Feature: project-modernization
    Property 5: Error Response Sanitization
    """
    
    @given(st.text(min_size=1))
    def test_error_response_no_stack_trace(self, internal_message: str):
        """
        For any internal error message, the client response
        should not contain stack trace information.
        """
        error = AppError(
            code=ErrorCode.MODEL_INFERENCE_FAILED,
            category=ErrorCategory.SERVER_ERROR,
            message="Processing failed",
            internal_message=internal_message
        )
        
        response = error.to_response()
        
        assert "Traceback" not in str(response)
        assert "File" not in str(response)
        assert internal_message not in str(response)
```

### CI Integration

The CI/CD pipeline implements comprehensive quality gates (Requirement 2):

```yaml
# .github/workflows/ci-cd.yml
name: CI/CD Pipeline

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  lint-and-format:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Install Poetry
        uses: snok/install-poetry@v1
      
      - name: Install dependencies
        run: poetry install --only dev
      
      - name: Run Ruff linting
        # Validates: Requirement 2.1
        run: poetry run ruff check .
      
      - name: Run Black formatting check
        # Validates: Requirement 2.2
        run: poetry run black --check .
      
      - name: Run isort import sorting check
        run: poetry run isort --check-only .

  type-check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Install Poetry
        uses: snok/install-poetry@v1
      
      - name: Install dependencies
        run: poetry install
      
      - name: Run MyPy type checking
        # Validates: Requirements 2.9, 9.4, 9.6
        run: poetry run mypy src/ --strict

  security:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Install Poetry
        uses: snok/install-poetry@v1
      
      - name: Install dependencies
        run: poetry install
      
      - name: Run Bandit security scan
        run: poetry run bandit -r src/ -ll
      
      - name: Run Safety dependency check
        run: poetry run safety check
      
      - name: Run pip-audit vulnerability scan
        run: poetry run pip-audit

  test:
    runs-on: ubuntu-latest
    needs: [lint-and-format, type-check]
    steps:
      - uses: actions/checkout@v4
      
      - name: Install Poetry
        uses: snok/install-poetry@v1
      
      - name: Install dependencies
        run: poetry install
      
      - name: Run unit tests
        # Validates: Requirement 2.3
        run: poetry run pytest tests/unit -v --cov=src --cov-report=xml
      
      - name: Run property tests
        # Validates: Requirement 2.4
        run: |
          poetry run pytest tests/property -v \
            --hypothesis-profile=ci \
            --hypothesis-seed=0
      
      - name: Run integration tests
        run: poetry run pytest tests/integration -v
      
      - name: Coverage check
        # Validates: Requirement 11.6
        run: poetry run coverage report --fail-under=80
      
      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          files: ./coverage.xml

  profiling:
    runs-on: ubuntu-latest
    needs: [test]
    steps:
      - uses: actions/checkout@v4
      
      - name: Install Poetry
        uses: snok/install-poetry@v1
      
      - name: Install dependencies
        run: poetry install
      
      - name: Run memory profiling
        # Validates: Requirement 2.5
        run: |
          poetry run python -m memory_profiler scripts/memory_baseline.py \
            --output results/memory_profile.json
      
      - name: Run latency profiling
        # Validates: Requirement 2.5
        run: |
          poetry run python scripts/latency_baseline.py \
            --output results/latency_profile.json
      
      - name: Check memory regression
        # Validates: Requirement 2.7
        run: |
          poetry run python scripts/check_performance_regression.py \
            results/memory_profile.json --type memory
      
      - name: Check latency regression
        # Validates: Requirement 2.8
        run: |
          poetry run python scripts/check_performance_regression.py \
            results/latency_profile.json --type latency
      
      - name: Memory leak detection
        # Validates: Requirement 10.4
        run: poetry run python scripts/detect_memory_leaks.py

  build:
    runs-on: ubuntu-latest
    needs: [test, profiling, security]
    if: github.ref == 'refs/heads/main'
    steps:
      - uses: actions/checkout@v4
      
      - name: Build Docker image
        run: docker build -t kyc-api:${{ github.sha }} -f docker/Dockerfile .
      
      - name: Push to ECR
        run: |
          aws ecr get-login-password | docker login --username AWS --password-stdin $ECR_REGISTRY
          docker push $ECR_REGISTRY/kyc-api:${{ github.sha }}

  deploy:
    runs-on: ubuntu-latest
    needs: [build]
    if: github.ref == 'refs/heads/main'
    steps:
      - uses: actions/checkout@v4
      
      - name: Install CDK
        run: npm install -g aws-cdk
      
      - name: Deploy to Lambda
        run: |
          cd infra
          cdk deploy --require-approval never
```

### Memory Leak Detection Script

```python
# scripts/detect_memory_leaks.py
"""Detect memory leaks by running repeated requests."""
import gc
import psutil
from typing import List

def detect_leaks(iterations: int = 100, threshold_mb: float = 50) -> bool:
    """Run repeated requests and check for memory growth."""
    process = psutil.Process()
    memory_samples: List[float] = []
    
    for i in range(iterations):
        # Simulate request processing
        # ... run test request
        
        gc.collect()
        memory_mb = process.memory_info().rss / 1024 / 1024
        memory_samples.append(memory_mb)
    
    # Check for consistent memory growth
    start_avg = sum(memory_samples[:10]) / 10
    end_avg = sum(memory_samples[-10:]) / 10
    growth = end_avg - start_avg
    
    if growth > threshold_mb:
        print(f"Memory leak detected: {growth:.2f}MB growth over {iterations} iterations")
        return False
    
    print(f"No memory leak detected: {growth:.2f}MB growth")
    return True
```

## Rate Limiting

### Rate Limiter Design

To protect against denial of service and ensure fair resource usage (Requirement 14.6), the system implements a token bucket rate limiter:

```python
from dataclasses import dataclass
from typing import Dict, Optional
from threading import Lock
from time import time

@dataclass
class RateLimitConfig:
    """Configuration for rate limiting."""
    requests_per_minute: int = 60
    burst_size: int = 10
    window_seconds: int = 60

class TokenBucketRateLimiter:
    """Thread-safe token bucket rate limiter."""
    
    def __init__(self, config: RateLimitConfig):
        self._config = config
        self._buckets: Dict[str, dict] = {}
        self._lock = Lock()
    
    def is_allowed(self, client_id: str) -> bool:
        """Check if request is allowed for client."""
        with self._lock:
            now = time()
            
            if client_id not in self._buckets:
                self._buckets[client_id] = {
                    "tokens": self._config.burst_size,
                    "last_update": now
                }
            
            bucket = self._buckets[client_id]
            elapsed = now - bucket["last_update"]
            
            # Refill tokens based on elapsed time
            refill = elapsed * (self._config.requests_per_minute / 60)
            bucket["tokens"] = min(
                self._config.burst_size,
                bucket["tokens"] + refill
            )
            bucket["last_update"] = now
            
            if bucket["tokens"] >= 1:
                bucket["tokens"] -= 1
                return True
            return False
    
    def get_retry_after(self, client_id: str) -> int:
        """Get seconds until next request is allowed."""
        with self._lock:
            if client_id not in self._buckets:
                return 0
            bucket = self._buckets[client_id]
            tokens_needed = 1 - bucket["tokens"]
            return int(tokens_needed * 60 / self._config.requests_per_minute) + 1
```

### Rate Limiting Middleware

```python
from flask import request, jsonify, g
from functools import wraps

def rate_limit(limiter: TokenBucketRateLimiter):
    """Decorator for rate limiting endpoints."""
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            client_id = request.headers.get("X-Client-ID", request.remote_addr)
            
            if not limiter.is_allowed(client_id):
                retry_after = limiter.get_retry_after(client_id)
                return jsonify({
                    "status": -1,
                    "code": "E201",
                    "message": "Rate limit exceeded",
                    "retry_after": retry_after
                }), 429, {"Retry-After": str(retry_after)}
            
            return f(*args, **kwargs)
        return wrapped
    return decorator
```

## Resource Protection

### DoS Protection Strategy

To protect against denial of service attacks (Requirement 14.3), the system implements multiple layers of resource protection:

```python
from threading import Semaphore
from queue import Queue, Full
from functools import wraps
from typing import Optional
import psutil

class ResourceProtector:
    """Protects system resources against exhaustion."""
    
    def __init__(self, config: 'Settings'):
        self._config = config
        self._request_semaphore = Semaphore(config.max_concurrent_requests)
        self._request_queue: Queue = Queue(maxsize=config.request_queue_size)
        self._memory_limit_mb = config.memory_limit_mb
    
    def acquire_request_slot(self, timeout: float = 5.0) -> bool:
        """Acquire a slot for processing a request."""
        return self._request_semaphore.acquire(timeout=timeout)
    
    def release_request_slot(self) -> None:
        """Release a request processing slot."""
        self._request_semaphore.release()
    
    def check_memory_available(self) -> bool:
        """Check if memory usage is within limits."""
        process = psutil.Process()
        current_mb = process.memory_info().rss / 1024 / 1024
        return current_mb < self._memory_limit_mb
    
    def get_current_load(self) -> dict:
        """Get current resource utilization."""
        process = psutil.Process()
        return {
            "memory_mb": process.memory_info().rss / 1024 / 1024,
            "memory_limit_mb": self._memory_limit_mb,
            "cpu_percent": process.cpu_percent(),
            "active_requests": self._config.max_concurrent_requests - self._request_semaphore._value,
            "max_concurrent": self._config.max_concurrent_requests,
        }

def resource_protected(protector: ResourceProtector):
    """Decorator to protect endpoints from resource exhaustion."""
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            # Check memory before processing
            if not protector.check_memory_available():
                return jsonify({
                    "status": -1,
                    "code": "E201",
                    "message": "Service temporarily unavailable due to high load"
                }), 503
            
            # Try to acquire request slot
            if not protector.acquire_request_slot(timeout=5.0):
                return jsonify({
                    "status": -1,
                    "code": "E202",
                    "message": "Too many concurrent requests"
                }), 503
            
            try:
                return f(*args, **kwargs)
            finally:
                protector.release_request_slot()
        
        return wrapped
    return decorator
```

### Request Size Limiting

```python
from flask import request, abort
from functools import wraps

def limit_request_size(max_size_mb: int):
    """Decorator to limit request body size."""
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            content_length = request.content_length
            if content_length and content_length > max_size_mb * 1024 * 1024:
                abort(413, description=f"Request too large. Maximum size: {max_size_mb}MB")
            return f(*args, **kwargs)
        return wrapped
    return decorator
```

## Input Sanitization

### Sanitization Strategy

To protect against injection attacks and malicious input (Requirement 14.2), the system implements multi-layer input sanitization:

```python
import re
from typing import Optional
from dataclasses import dataclass

@dataclass
class SanitizationResult:
    """Result of input sanitization."""
    is_safe: bool
    sanitized_value: Optional[str]
    threat_detected: Optional[str] = None

class InputSanitizer:
    """Sanitizes and validates user input."""
    
    # Patterns for common attack vectors
    SQL_INJECTION_PATTERNS = [
        r"(\b(SELECT|INSERT|UPDATE|DELETE|DROP|UNION|ALTER)\b)",
        r"(--|;|'|\"|\bOR\b|\bAND\b).*=",
    ]
    
    XSS_PATTERNS = [
        r"<script[^>]*>.*?</script>",
        r"javascript:",
        r"on\w+\s*=",
    ]
    
    PATH_TRAVERSAL_PATTERNS = [
        r"\.\./",
        r"\.\.\\",
        r"%2e%2e[/\\]",
    ]
    
    def sanitize_string(self, value: str) -> SanitizationResult:
        """Sanitize a string input."""
        if not value:
            return SanitizationResult(is_safe=True, sanitized_value=value)
        
        # Check for SQL injection
        for pattern in self.SQL_INJECTION_PATTERNS:
            if re.search(pattern, value, re.IGNORECASE):
                return SanitizationResult(
                    is_safe=False,
                    sanitized_value=None,
                    threat_detected="SQL injection pattern detected"
                )
        
        # Check for XSS
        for pattern in self.XSS_PATTERNS:
            if re.search(pattern, value, re.IGNORECASE):
                return SanitizationResult(
                    is_safe=False,
                    sanitized_value=None,
                    threat_detected="XSS pattern detected"
                )
        
        # Check for path traversal
        for pattern in self.PATH_TRAVERSAL_PATTERNS:
            if re.search(pattern, value, re.IGNORECASE):
                return SanitizationResult(
                    is_safe=False,
                    sanitized_value=None,
                    threat_detected="Path traversal pattern detected"
                )
        
        # HTML encode special characters
        sanitized = (
            value
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
            .replace("'", "&#x27;")
        )
        
        return SanitizationResult(is_safe=True, sanitized_value=sanitized)
    
    def sanitize_base64_image(self, value: str) -> SanitizationResult:
        """Validate and sanitize base64 image input."""
        import base64
        
        # Remove data URL prefix if present
        if value.startswith("data:"):
            try:
                _, value = value.split(",", 1)
            except ValueError:
                return SanitizationResult(
                    is_safe=False,
                    sanitized_value=None,
                    threat_detected="Invalid data URL format"
                )
        
        # Validate base64 encoding
        try:
            decoded = base64.b64decode(value, validate=True)
            # Check for valid image magic bytes
            if not self._is_valid_image_header(decoded):
                return SanitizationResult(
                    is_safe=False,
                    sanitized_value=None,
                    threat_detected="Invalid image format"
                )
            return SanitizationResult(is_safe=True, sanitized_value=value)
        except Exception:
            return SanitizationResult(
                is_safe=False,
                sanitized_value=None,
                threat_detected="Invalid base64 encoding"
            )
    
    def _is_valid_image_header(self, data: bytes) -> bool:
        """Check for valid image magic bytes."""
        # JPEG
        if data[:2] == b'\xff\xd8':
            return True
        # PNG
        if data[:8] == b'\x89PNG\r\n\x1a\n':
            return True
        # GIF
        if data[:6] in (b'GIF87a', b'GIF89a'):
            return True
        return False
```

## Model Versioning

### Model Initialization Strategy

To address Requirements 3.4, 3.9, and 13.3 (model initialization strategy), ML models are loaded exactly once at application startup and reused across all requests:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        MODEL INITIALIZATION FLOW                             │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  Application Start                                                           │
│       │                                                                      │
│       ▼                                                                      │
│  ┌─────────────────┐                                                        │
│  │ ModelRegistry() │ ◄── Singleton pattern ensures single instance          │
│  └────────┬────────┘                                                        │
│           │                                                                  │
│           ▼                                                                  │
│  ┌─────────────────┐                                                        │
│  │  initialize()   │ ◄── Called once at startup                             │
│  └────────┬────────┘                                                        │
│           │                                                                  │
│           ├──► Load aadhaar_front model                                     │
│           ├──► Load aadhaar_back model                                      │
│           ├──► Load pan model                                               │
│           ├──► Load segmentation model                                      │
│           └──► Load classification model                                    │
│                                                                              │
│  Request Processing (N requests)                                            │
│       │                                                                      │
│       ▼                                                                      │
│  ┌─────────────────┐                                                        │
│  │  get_model()    │ ◄── Returns pre-loaded model (no loading)              │
│  └─────────────────┘                                                        │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

**Design Decision**: Models are loaded at startup rather than on-demand because:
1. **Predictable latency**: First request doesn't incur model loading overhead
2. **Fail-fast**: Startup validation catches missing/corrupt model files immediately
3. **Memory efficiency**: Single model instance shared across all requests
4. **Lambda optimization**: Container reuse keeps models warm across invocations

### Model Version Management

To support model versioning and graceful transitions (Requirements 13.2, 13.4):

```python
from dataclasses import dataclass
from typing import Dict, Optional
from pathlib import Path
from datetime import datetime

@dataclass
class ModelVersion:
    """Metadata for a model version."""
    name: str
    version: str
    path: Path
    loaded_at: Optional[datetime] = None
    metrics: Optional[Dict] = None

class VersionedModelRegistry(ModelRegistry):
    """Extended model registry with versioning support."""
    
    def __init__(self):
        super().__init__()
        self._versions: Dict[str, ModelVersion] = {}
        self._active_versions: Dict[str, str] = {}
    
    def register_version(
        self,
        name: str,
        version: str,
        path: Path
    ) -> ModelVersion:
        """Register a new model version."""
        key = f"{name}:{version}"
        model_version = ModelVersion(
            name=name,
            version=version,
            path=path
        )
        self._versions[key] = model_version
        return model_version
    
    def load_version(self, name: str, version: str) -> None:
        """Load a specific model version."""
        key = f"{name}:{version}"
        if key not in self._versions:
            raise ValueError(f"Model version not registered: {key}")
        
        model_version = self._versions[key]
        self._models[name] = YOLO(str(model_version.path))
        model_version.loaded_at = datetime.utcnow()
        self._active_versions[name] = version
    
    def get_active_version(self, name: str) -> Optional[str]:
        """Get the currently active version for a model."""
        return self._active_versions.get(name)
    
    def transition_version(
        self,
        name: str,
        new_version: str,
        graceful: bool = True
    ) -> None:
        """Transition to a new model version."""
        old_version = self._active_versions.get(name)
        
        if graceful and old_version:
            # Load new version alongside old
            self.load_version(name, new_version)
            # Old version can be unloaded after traffic drains
        else:
            self.load_version(name, new_version)
```

### Model Path Configuration

```python
# Model paths follow versioned structure
MODEL_PATHS = {
    "aadhaar_front": {
        "v1.0": "weights/aadhaar_front/v1.0/best.pt",
        "v1.1": "weights/aadhaar_front/v1.1/best.pt",
    },
    "aadhaar_back": {
        "v1.0": "weights/aadhaar_back/v1.0/best.pt",
    },
    "pan": {
        "v1.0": "weights/pan/v1.0/best.pt",
    },
}
```

## Code Cleanup Strategy

### Anti-Pattern Removal Plan

To address Requirement 15 (Code Cleanup and Anti-Pattern Removal), the following patterns will be eliminated:

#### 1. Duplicate Code Consolidation

```python
# BEFORE: Duplicate is_valid_aadhaar in multiple files
# models/aadharvalidation.py
def is_valid_aadhaar(number):
    # implementation A
    pass

# controllers/aadhaar_front_ocr_controllers.py  
def is_valid_aadhaar(number):
    # implementation B (slightly different)
    pass

# AFTER: Single source of truth in domain layer
# src/kyc_api/domain/validators/aadhaar_validator.py
class AadhaarValidator:
    @staticmethod
    def is_valid(number: str) -> bool:
        """Single implementation using Verhoeff checksum."""
        pass
```

#### 2. Hardcoded Values Extraction

```python
# BEFORE: Hardcoded values scattered in code
host = "192.168.1.100"  # Hardcoded IP
timeout = 30  # Magic number

# AFTER: Centralized configuration
# src/kyc_api/infrastructure/config/settings.py
class Settings(BaseSettings):
    host: str = Field(..., env="HOST")
    timeout: int = Field(30, env="REQUEST_TIMEOUT")
```

#### 3. Business Logic in Views

```python
# BEFORE: Business logic in blueprint
@blueprint.route('/aadhaar/front', methods=['POST'])
def extract_aadhaar_front():
    # 100+ lines of business logic mixed with HTTP handling
    pass

# AFTER: Clean separation
@blueprint.route('/aadhaar/front', methods=['POST'])
def extract_aadhaar_front():
    request_dto = AadhaarFrontRequest.from_flask(request)
    result = extract_aadhaar_front_use_case.execute(request_dto)
    return jsonify(result.to_dict())
```

#### 4. Repetitive Object Creation

```python
# BEFORE: Creating new instances per request
def process():
    model = YOLO("weights/best.pt")  # Loaded every request
    
# AFTER: Singleton pattern
def process():
    model = ModelRegistry().get_model("aadhaar_front")  # Reused
```

### Cleanup Checklist

- [ ] Remove all `# TODO` and `# FIXME` comments or address them
- [ ] Remove commented-out code blocks
- [ ] Consolidate duplicate validation functions
- [ ] Extract hardcoded values to configuration
- [ ] Move business logic from blueprints to use cases
- [ ] Replace per-request object creation with singletons
- [ ] Remove unused imports and dead code paths

## Profiling Gates

### Memory and Latency Baselines

To enforce performance requirements (Requirements 2.7, 2.8, 10.1-10.4):

```python
# scripts/baselines.py
PERFORMANCE_BASELINES = {
    "endpoints": {
        "/aadhaar/front": {
            "p50_latency_ms": 500,
            "p95_latency_ms": 1500,
            "p99_latency_ms": 3000,
            "max_memory_mb": 512,
        },
        "/aadhaar/back": {
            "p50_latency_ms": 500,
            "p95_latency_ms": 1500,
            "p99_latency_ms": 3000,
            "max_memory_mb": 512,
        },
        "/pan": {
            "p50_latency_ms": 400,
            "p95_latency_ms": 1200,
            "p99_latency_ms": 2500,
            "max_memory_mb": 400,
        },
        "/face-match": {
            "p50_latency_ms": 800,
            "p95_latency_ms": 2000,
            "p99_latency_ms": 4000,
            "max_memory_mb": 600,
        },
    },
    "model_inference": {
        "aadhaar_front": {"max_ms": 200},
        "aadhaar_back": {"max_ms": 200},
        "pan": {"max_ms": 150},
        "classification": {"max_ms": 100},
        "segmentation": {"max_ms": 150},
    },
    "memory": {
        "startup_max_mb": 2048,
        "per_request_delta_mb": 100,
        "leak_threshold_mb": 50,
    }
}
```

### Profiling Gate Script

```python
# scripts/check_performance_regression.py
import json
import sys
from pathlib import Path

def check_regression(results_file: Path, baselines: dict) -> bool:
    """Check if performance results exceed baselines."""
    with open(results_file) as f:
        results = json.load(f)
    
    failures = []
    
    for endpoint, metrics in results.get("endpoints", {}).items():
        baseline = baselines["endpoints"].get(endpoint, {})
        
        if metrics.get("p95_latency_ms", 0) > baseline.get("p95_latency_ms", float("inf")):
            failures.append(
                f"{endpoint}: p95 latency {metrics['p95_latency_ms']}ms "
                f"exceeds baseline {baseline['p95_latency_ms']}ms"
            )
        
        if metrics.get("max_memory_mb", 0) > baseline.get("max_memory_mb", float("inf")):
            failures.append(
                f"{endpoint}: memory {metrics['max_memory_mb']}MB "
                f"exceeds baseline {baseline['max_memory_mb']}MB"
            )
    
    if failures:
        print("Performance regression detected:")
        for f in failures:
            print(f"  - {f}")
        return False
    
    print("All performance checks passed")
    return True

if __name__ == "__main__":
    from baselines import PERFORMANCE_BASELINES
    success = check_regression(Path(sys.argv[1]), PERFORMANCE_BASELINES)
    sys.exit(0 if success else 1)
```

## Lambda Startup Optimization

### Startup Metrics Logging

To address Requirements 19.10 and 19.11 (Lambda startup logging):

```python
# src/kyc_api/app/lambda/handler.py
import time
import psutil
from kyc_api.infrastructure.logging import get_logger

logger = get_logger(__name__)

class LambdaStartupTracker:
    """Track and log Lambda cold start metrics."""
    
    def __init__(self):
        self._start_time = time.perf_counter()
        self._memory_before = self._get_memory_mb()
        self._model_load_times: dict = {}
    
    def _get_memory_mb(self) -> float:
        process = psutil.Process()
        return process.memory_info().rss / 1024 / 1024
    
    def record_model_load(self, model_name: str, duration_ms: float) -> None:
        """Record individual model load time."""
        self._model_load_times[model_name] = duration_ms
    
    def finalize(self) -> dict:
        """Log final startup metrics."""
        total_time_ms = (time.perf_counter() - self._start_time) * 1000
        memory_after = self._get_memory_mb()
        
        metrics = {
            "startup_time_ms": total_time_ms,
            "memory_before_mb": self._memory_before,
            "memory_after_mb": memory_after,
            "memory_delta_mb": memory_after - self._memory_before,
            "model_load_times": self._model_load_times,
        }
        
        logger.info(
            "Lambda cold start completed",
            extra={"startup_metrics": metrics}
        )
        
        return metrics

# Global tracker for cold start
_startup_tracker: LambdaStartupTracker = None
_is_cold_start = True

def lambda_handler(event, context):
    """AWS Lambda entry point with startup tracking."""
    global _startup_tracker, _is_cold_start
    
    if _is_cold_start:
        _startup_tracker = LambdaStartupTracker()
        
        # Initialize application
        app = create_app(startup_tracker=_startup_tracker)
        
        _startup_tracker.finalize()
        _is_cold_start = False
    
    return handler(event, context)
```

## CDK Infrastructure

### Lambda Stack

```python
# infra/stacks/kyc_api_stack.py
from aws_cdk import (
    Stack,
    Duration,
    aws_lambda as lambda_,
    aws_apigateway as apigw,
    aws_ecr_assets as ecr_assets,
    aws_logs as logs,
)
from constructs import Construct

class KycApiStack(Stack):
    def __init__(self, scope: Construct, id: str, **kwargs):
        super().__init__(scope, id, **kwargs)
        
        # Docker image for Lambda
        docker_image = ecr_assets.DockerImageAsset(
            self, "KycApiImage",
            directory=".",
            file="docker/Dockerfile.lambda"
        )
        
        # Lambda function
        handler = lambda_.DockerImageFunction(
            self, "KycApiHandler",
            code=lambda_.DockerImageCode.from_ecr(
                docker_image.repository,
                tag=docker_image.image_tag
            ),
            memory_size=3008,  # 3GB for ML models
            timeout=Duration.seconds(60),
            environment={
                "ENVIRONMENT": "production",
                "LOG_LEVEL": "INFO",
            },
            log_retention=logs.RetentionDays.ONE_WEEK,
        )
        
        # API Gateway
        api = apigw.LambdaRestApi(
            self, "KycApi",
            handler=handler,
            proxy=True,
        )
```

### Lambda Handler

```python
# src/kyc_api/app/lambda/handler.py
import json
from mangum import Mangum
from kyc_api.app.flask.app import create_app

# Initialize app once (singleton for warm starts)
app = create_app()
handler = Mangum(app, lifespan="off")

def lambda_handler(event, context):
    """AWS Lambda entry point."""
    return handler(event, context)
```

## Design Decisions Summary

This section consolidates key architectural decisions and their rationales:

| Decision | Choice | Rationale | Requirements |
|----------|--------|-----------|--------------|
| Dependency Management | Poetry | Reproducible builds, better dependency resolution, modern tooling | 1.1-1.6 |
| Architecture Pattern | Clean/Hexagonal | Separation of concerns, testability, maintainability | 4.1-4.7 |
| Singleton Pattern | Thread-safe with atexit cleanup | Resource efficiency, proper lifecycle management | 5.1-5.6 |
| Logging Format | Structured JSON | Machine-parseable, supports distributed tracing | 6.1-6.8 |
| Log Persistence | Crash-safe file handler with signal handling | Ensures logs survive crashes and termination | 6.9-6.16 |
| Error Handling | Taxonomy-based with fault isolation | Consistent responses, security (no internal leakage) | 8.1-8.6 |
| Configuration | Pydantic BaseSettings | Type safety, validation, environment overrides | 12.1-12.6 |
| Security Defaults | Most restrictive | Secure by default, explicit opt-in for less secure options | 14.5 |
| Model Loading | Startup singleton | Predictable latency, fail-fast, Lambda optimization | 3.4, 3.9, 13.3 |
| Testing Strategy | Unit + Property-based | Comprehensive coverage, universal property verification | 11.1-11.6 |
| Type Safety | MyPy strict mode in CI | Catch type errors early, enforce type hints | 2.9, 9.4, 9.6 |
| Deployment | Multi-environment (Local/Docker/Lambda) | Flexibility, scaling options, development ease | 3.1-3.10 |

### Key Trade-offs

1. **Startup Time vs. Request Latency**: Loading all models at startup increases cold start time but ensures consistent request latency. This trade-off favors predictable performance over faster initial startup.

2. **Memory Usage vs. Performance**: Keeping models in memory as singletons uses more baseline memory but eliminates per-request loading overhead. For ML workloads, this is the correct trade-off.

3. **Strict Layer Boundaries vs. Development Speed**: Enforcing import boundaries adds development overhead but ensures long-term maintainability and testability.

4. **Secure Defaults vs. Ease of Use**: Defaulting to restrictive security settings requires explicit configuration for less secure options, prioritizing security over convenience.

## Requirements Traceability Matrix

| Requirement | Design Component | Correctness Property |
|-------------|------------------|---------------------|
| 1.1-1.6 | Poetry Configuration, Dependency Validation | Property 27 |
| 2.1-2.2 | CI/CD Pipeline (lint-and-format job) | N/A (tooling) |
| 2.3 | CI/CD Pipeline (test job - unit tests) | N/A (tooling) |
| 2.4 | CI/CD Pipeline (test job - property tests) | N/A (tooling) |
| 2.5 | CI/CD Pipeline (profiling job) | N/A (tooling) |
| 2.6 | CI/CD Pipeline (build job) | N/A (tooling) |
| 2.7-2.8 | Profiling Gates, Performance Baselines | Properties 20, 21 |
| 2.9 | CI/CD Pipeline (type-check job) | Property 25 |
| 3.1-3.10 | Multi-Environment Deployment, Concurrency Model | Properties 15, 33 |
| 4.1-4.7 | Clean Architecture, Directory Structure | Property 2 |
| 5.1-5.6 | Singleton Services, ModelRegistry | Properties 1, 29 |
| 6.1-6.8 | Structured Logging, Context Variables | Properties 3, 4 |
| 6.9-6.12 | FileLoggingService, /getLogs endpoint | N/A (infrastructure) |
| 6.13-6.16 | CrashSafeFileHandler, Signal Handlers | Properties 4a, 4b |
| 7.1-7.6 | Metrics Emitter, Distributed Tracing | Properties 22, 23, 30 |
| 8.1-8.6 | Error Taxonomy, ErrorHandler | Properties 5, 6, 7 |
| 9.1-9.3 | Schema Validation Middleware | Properties 8, 9 |
| 9.4, 9.6 | MyPy Configuration, CI Type Checking | Property 25 |
| 9.5 | OpenAPI Code Generation | Property 28 |
| 10.1-10.6 | Performance Baselines, Profiling | Properties 20, 21, 23 |
| 11.1-11.6 | Testing Infrastructure | Property 26 |
| 12.1-12.6 | Settings, Secrets Manager | Properties 10, 11, 12 |
| 13.1-13.6 | Training Separation, Model Versioning | Property 33 |
| 14.1-14.6 | Security Scanning, Input Sanitization, Rate Limiting | Properties 13, 14, 24, 31, 32 |
| 15.1-15.6 | Code Cleanup Strategy | N/A (refactoring) |
| 16.1-16.6 | Documentation Strategy | N/A (documentation) |
| 17.1-17.8 | OpenAPI Specification | Property 28 |
| 18.1-18.6 | Resource Cleanup, Memory Tracking | Properties 15, 16 |
| 19.1-19.11 | Startup Validation, Health Checks | Properties 17, 18, 19 |
