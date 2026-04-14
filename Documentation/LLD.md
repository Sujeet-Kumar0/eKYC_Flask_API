# Low-Level Design Document

## KYC-API System

*Detailed technical design and architecture documentation for the KYC-API identity verification system.*

---

## Table of Contents

1. [System Overview](#1-system-overview)
2. [Architecture Pattern](#2-architecture-pattern)
3. [View Layer - Flask Blueprints](#3-view-layer---flask-blueprints)
4. [Controller Layer](#4-controller-layer)
5. [Model Layer](#5-model-layer)
6. [Data Models](#6-data-models)
7. [Request Flow Diagrams](#7-request-flow-diagrams)
8. [Error Handling](#8-error-handling)

---

## 1. System Overview

The KYC-API is a Flask-based REST API system designed for automated identity document verification. The system processes Indian identity documents (Aadhaar, PAN) using machine learning models for field detection and OCR for text extraction.

### Core Capabilities

- **Document OCR**: Extract structured data from Aadhaar (front/back) and PAN cards
- **Face Matching**: Compare faces between documents and photos using DeepFace and AWS Rekognition
- **Aadhaar Masking**: Mask sensitive information on Aadhaar cards
- **Document Classification**: Automatically identify document types
- **Document Segmentation**: Isolate document regions from images

### Technology Stack

| Component | Technology |
|-----------|------------|
| Web Framework | Flask 2.x |
| ML Framework | YOLO (Ultralytics) |
| OCR Services | Google Cloud Vision, AWS Textract |
| Face Matching | DeepFace, AWS Rekognition |
| Image Processing | PIL/Pillow, OpenCV |
| Runtime | Python 3.10+ |

---

## 2. Architecture Pattern

The KYC-API follows the **Model-View-Controller (MVC)** architectural pattern, adapted for a REST API context.

### MVC Component Mapping

```
┌─────────────────────────────────────────────────────────────────┐
│                        KYC-API Architecture                      │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐       │
│  │    VIEW      │    │  CONTROLLER  │    │    MODEL     │       │
│  │  (Blueprints)│───▶│  (Controllers)│───▶│   (ML/OCR)   │       │
│  └──────────────┘    └──────────────┘    └──────────────┘       │
│         │                   │                   │                │
│         │                   │                   │                │
│         ▼                   ▼                   ▼                │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐       │
│  │ HTTP Routes  │    │ Business     │    │ YOLO Models  │       │
│  │ Request      │    │ Logic        │    │ TextExtractor│       │
│  │ Validation   │    │ Data Flow    │    │ DeepFace     │       │
│  │ Response     │    │ Orchestration│    │ AWS Services │       │
│  └──────────────┘    └──────────────┘    └──────────────┘       │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### Layer Responsibilities

| Layer | Location | Responsibility |
|-------|----------|----------------|
| **View** | `app/blueprints/` | HTTP routing, request parsing, response formatting |
| **Controller** | `controllers/` | Business logic orchestration, data transformation |
| **Model** | `models/` | ML inference, OCR processing, external service calls |
| **Data Models** | `data_models/` | Data structures and response schemas |

### High-Level Component Diagram

```mermaid
graph TB
    subgraph "Client Layer"
        Client[HTTP Client]
    end
    
    subgraph "Application Layer"
        Flask[Flask App]
        subgraph "Blueprints"
            MainBP[main_blueprint]
            AadhaarBP[aadhaar_o_c_r_blueprint]
            PANBP[panocr_blueprint]
            FaceBP[facematching_blueprint]
        end
    end
    
    subgraph "Controller Layer"
        Factory[Controller Factory]
        OCRCtrl[OCRController Base]
        AadhaarFrontCtrl[AadhaarFrontOCRController]
        AadhaarBackCtrl[AadhaarBackOCRController]
        PANCtrl[PANOCRController]
        FaceCtrl[FaceMatchingController]
    end
    
    subgraph "Model Layer"
        YOLO[YOLO Models]
        TextExt[TextExtractor]
        DeepFace[FaceMatchingModel]
        AWSFace[FaceMatchingAWSModel]
        Classify[Classification Model]
        Segment[Segmentation Model]
    end
    
    subgraph "External Services"
        GCP[Google Cloud Vision]
        AWS[AWS Rekognition]
    end
    
    Client --> Flask
    Flask --> MainBP
    Flask --> AadhaarBP
    Flask --> PANBP
    Flask --> FaceBP
    
    AadhaarBP --> Factory
    PANBP --> Factory
    FaceBP --> Factory
    
    Factory --> AadhaarFrontCtrl
    Factory --> AadhaarBackCtrl
    Factory --> PANCtrl
    Factory --> FaceCtrl
    
    AadhaarFrontCtrl --> OCRCtrl
    AadhaarBackCtrl --> OCRCtrl
    PANCtrl --> OCRCtrl
    
    OCRCtrl --> YOLO
    OCRCtrl --> TextExt
    OCRCtrl --> Classify
    OCRCtrl --> Segment
    
    FaceCtrl --> DeepFace
    FaceCtrl --> AWSFace
    
    TextExt --> GCP
    AWSFace --> AWS
```



---

## 3. View Layer - Flask Blueprints

The View layer consists of Flask Blueprints that handle HTTP routing, request validation, and response formatting. Blueprints are registered in `app/blueprints/__init__.py`.

### Blueprint Registration

```python
# app/blueprints/__init__.py
def register_blueprints(app):
    app.register_blueprint(main_bp)
    app.register_blueprint(panocr_bp)
    app.register_blueprint(aadhaarocr_bp)
    app.register_blueprint(errors_bp)
    app.register_blueprint(facematching_bp)
```

### 3.1 Main Blueprint (`main_blueprint.py`)

Handles system status and administrative endpoints.

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Health check - returns API running status |
| `/getLogs` | GET | Download application logs as ZIP file |

**Response Example - Health Check:**
```json
{
    "status": "API is running"
}
```

### 3.2 Aadhaar OCR Blueprint (`aadhaar_o_c_r_blueprint.py`)

Handles all Aadhaar card processing endpoints.

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/aadhaarfrontextract` | POST | Extract data from Aadhaar front side |
| `/aadhaarbackextract` | POST | Extract data from Aadhaar back side |
| `/aadhaarmasking` | POST | Mask Aadhaar number on card image |

**Request Format:**
```json
{
    "image": "<base64_string_or_url>",
    "classification": true,
    "segmentation": true
}
```

**Request Parameters:**
| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `image` | string | Yes | - | Base64 encoded image or URL |
| `classification` | boolean | No | true | Enable document type classification |
| `segmentation` | boolean | No | true | Enable document segmentation |

### 3.3 PAN OCR Blueprint (`panocr_blueprint.py`)

Handles PAN card processing.

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/panextract` | POST | Extract data from PAN card |

**Request Format:** Same as Aadhaar OCR endpoints.

### 3.4 Face Matching Blueprint (`facematching_blueprint.py`)

Handles face comparison operations.

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/aadhaarfacematch` | POST | Compare two face images |
| `/kotakAadhaarFaceMatch` | POST | Compare faces with AWS (photo provided) |
| `/manual/aadhaarFaceMatch` | POST | Manual face matching with custom options |

**Request Format - Standard:**
```json
{
    "image1": "<base64_string_or_url>",
    "image2": "<base64_string_or_url>"
}
```

**Request Format - Manual Mode:**
```json
{
    "image1": "<base64_string_or_url>",
    "image2": "<base64_string_or_url>",
    "use_aws": false,
    "photo_provided": false,
    "deepface": {
        "model": "Dlib",
        "backend": "dlib",
        "metric": "cosine",
        "enforce_detection": true,
        "align": true
    }
}
```

### Blueprint Utility Functions

Located in `app/blueprints/utils.py`:

```python
def get_image(image_key="image"):
    """
    Extract image from request (JSON, form data, or file upload).
    Returns: (image, classification_flag, segmentation_flag)
    """

def create_response(response):
    """
    Format ResponseData object as JSON response.
    Returns 400 status for error responses.
    """
```



---

## 4. Controller Layer

The Controller layer orchestrates business logic, coordinating between the View layer and Model layer. Controllers are instantiated via the Factory pattern.

### 4.1 Controller Factory (`controllers/factory.py`)

The Factory pattern centralizes controller instantiation and model loading, ensuring YOLO models are loaded once and reused.

```python
# Pre-loaded YOLO models (singleton pattern)
aadhaar_front_model = YOLO(Path.AADHAAR_FRONT_WEIGHTS_PATH)
aadhaar_back_model = YOLO(Path.AADHAAR_BACK_WEIGHTS_PATH)
pan_model = YOLO(Path.PAN_MODEL)

# Factory functions
def create_aadhaar_front_ocr_controller():
    return AadhaarFrontOCRController(aadhaar_front_model, segmentation_model)

def create_aadhaar_back_ocr_controller():
    return AadhaarBackOCRController(aadhaar_back_model, segmentation_model)

def create_pan_ocr_controller():
    return PANOCRController(pan_model, segmentation_model)

def create_face_matching():
    return FaceMatchingController()

def create_aadhaar_masking_controller():
    return AadhaarMaskingController()
```

**Factory Pattern Benefits:**
- Centralized model loading reduces memory usage
- Consistent controller initialization
- Easy to swap implementations for testing

### 4.2 OCRController Base Class (`controllers/o_c_r_controller.py`)

Abstract base class providing common OCR processing logic for all document types.

```python
class OCRController:
    def __init__(self, model, idType):
        self.model = model                              # YOLO model
        self.idType: IdType = idType                    # Document type enum
        self.segmentation_model = SegmentationModel()   # Image segmentation
        self.classification_model = Classification_Model()  # Document classifier
        self.image_loader = ImageLoader()               # Image loading utility
        self.text_extractor = TextExtractor()           # OCR service wrapper
```

**Core Methods:**

| Method | Description |
|--------|-------------|
| `main(image, classification, segmentation)` | Main async processing pipeline |
| `process_results(results)` | Abstract - Process YOLO detection results |
| `extract_data(result_data, cropped_img)` | Abstract - Extract text from detected fields |
| `_id_map()` | Map IdType to configuration (messages, data model, class indices) |

**Processing Pipeline:**

```
1. Load Image (ImageLoader)
       ↓
2. Classification Check (optional)
       ↓
3. Segmentation/Cropping (optional)
       ↓
4. YOLO Field Detection
       ↓
5. Process Detection Results
       ↓
6. Extract Text from Fields (OCR)
       ↓
7. Return ResponseData
```

### 4.3 AadhaarFrontOCRController

Extracts data from Aadhaar card front side.

**Detected Fields:**
| Label ID | Field Name |
|----------|------------|
| 0 | Aadhaar Number |
| 1 | Date of Birth |
| 2 | Emblem |
| 3 | Gender |
| 4 | GOI Symbol |
| 5 | Issue Date |
| 6 | Name |
| 7 | Photo |
| 8 | VID |

**Validation Logic:**
- Aadhaar number validated using Verhoeff checksum algorithm
- Document validated if emblem (2) and GOI symbol (4) are detected

**Output Data Model:**
```python
{
    "name": "",
    "DOB": "",
    "aadhaarNumber": "",
    "gender": "",
    "father": "",
    "issueDate": "",
    "idType": "AADHAARFRONT"
}
```

### 4.4 AadhaarBackOCRController

Extracts data from Aadhaar card back side.

**Detected Fields:**
| Label ID | Field Name |
|----------|------------|
| 0 | Aadhaar Number |
| 1 | Address |
| 2 | Emblem |
| 3 | UIDAI Icon |
| 4 | UIDAI Symbol |
| 5 | VID |

**Address Processing:**
- Raw address text processed via `process_address()` model
- Extracts: full address, pincode, state, district

**Output Data Model:**
```python
{
    "address": "",
    "district": "",
    "city": "",
    "state": "",
    "pinCode": "",
    "aadhaarNumber": ""
}
```

### 4.5 PANOCRController

Extracts data from PAN cards.

**Detected Fields:**
| Label ID | Field Name |
|----------|------------|
| 0 | Date of Birth |
| 1 | Father Name |
| 2 | Name |
| 3 | PAN Number |

**PAN Validation:**
- Regex pattern: `[A-Z]{5}[0-9]{4}[A-Z]{1}`
- Example: `ABCDE1234F`

**Output Data Model:**
```python
{
    "name": "",
    "fatherName": "",
    "DOB": "",
    "pan": ""
}
```

### 4.6 FaceMatchingController

Handles face comparison between two images.

**Initialization:**
```python
class FaceMatchingController:
    def __init__(self):
        self.image_loader = ImageLoader()
        self.model1 = FaceMatchingModel()      # DeepFace
        self.model2 = FaceMatchingAWSModel()   # AWS Rekognition
```

**Verification Flow:**
```
1. Validate input images (URL or Base64)
       ↓
2. Load images in parallel (ThreadPoolExecutor)
       ↓
3. Try DeepFace verification (5s timeout)
       ↓
4. If DeepFace fails/returns false → Fallback to AWS Rekognition
       ↓
5. Return verification result with confidence score
```

**Key Method:**
```python
def verify(self, image1, image2, deepface={}, useAWS=None, photo_provided=False):
    """
    Compare two face images.
    
    Args:
        image1: First image (base64 or URL)
        image2: Second image (base64 or URL)
        deepface: DeepFace configuration options
        useAWS: Force AWS Rekognition usage
        photo_provided: If True, skip photo extraction from Aadhaar
    
    Returns:
        ResponseData with verified status and confidence score
    """
```



---

## 5. Model Layer

The Model layer contains ML models, OCR services, and external service integrations.

### 5.1 YOLO Models for Field Detection

YOLO (You Only Look Once) models detect specific fields on identity documents.

**Model Files:**
| Model | Path | Purpose |
|-------|------|---------|
| Aadhaar Front | `weights/best.pt` | Detect fields on Aadhaar front |
| Aadhaar Back | `weights/best2.pt` | Detect fields on Aadhaar back |
| PAN | `weights/best3.pt` | Detect fields on PAN card |
| Segmentation | `weights/segementation_weights.pt` | Isolate document from background |
| Classification | `weights/classification.pt` | Identify document type |
| Passport | `weights/passport_weights.pt` | Detect fields on passport |

**YOLO Output Structure:**
```python
results = model(source=image)
for box in results[0].boxes:
    bbox = box.data[0][:4]      # Bounding box coordinates [x1, y1, x2, y2]
    confidence = box.data[0][4]  # Detection confidence
    label = box.data[0][5]       # Class label ID
```

### 5.2 Classification Model (`models/classify_model.py`)

Classifies input images to determine document type.

**Class Mapping:**
| Class ID | Document Type |
|----------|---------------|
| 0 | Aadhaar Back |
| 1 | Aadhaar Front |
| 2 | PAN Card |

**Usage:**
```python
classification_model = Classification_Model()
class_id = classification_model.call_classification_model(image)
```

### 5.3 Segmentation Model (`models/segmentation_model.py`)

Isolates the document region from the background image.

**Class Mapping:**
| Class ID | Document Type |
|----------|---------------|
| 0 | Aadhaar Card |
| 1 | PAN Card |

**Output:**
- Cropped image containing only the document
- Confidence score for the segmentation

### 5.4 TextExtractor (`models/text_extraction/text_extractor.py`)

Wrapper for OCR services to extract text from cropped field images.

**Available Methods:**

| Method | Service | Description |
|--------|---------|-------------|
| `call_GCP(image)` | Google Cloud Vision | Primary OCR service |
| `call_ocr_via_api(image)` | Internal API (AWS Textract) | Alternative OCR endpoint |

**Google Cloud Vision Integration:**
```python
def call_GCP(self, image):
    content = self._image_to_bytes(image)
    client = vision.ImageAnnotatorClient()
    image = vision.Image(content=content)
    response = client.text_detection(image=image)
    texts = response.text_annotations
    return texts[0].description if texts else ""
```

**Internal OCR API:**
- Endpoint: `http://172.16.3.215:8080/isuocr`
- Input: Base64 encoded image
- Output: Extracted text blocks

### 5.5 FaceMatchingModel - DeepFace (`models/facematching_own_model.py`)

Local face matching using the DeepFace library.

**Configuration:**
```python
class FaceMatchingModel:
    def __init__(self):
        self.models = ["Dlib"]
        self.metrics = ["cosine", "euclidean", "euclidean_l2"]
        self.backends = ["dlib"]
```

**Supported Options:**
| Parameter | Options |
|-----------|---------|
| Models | VGG-Face, Facenet, Facenet512, OpenFace, DeepFace, DeepID, ArcFace, Dlib, SFace |
| Backends | opencv, ssd, dlib, mtcnn, retinaface, mediapipe |
| Metrics | cosine, euclidean, euclidean_l2 |

**Verification Method:**
```python
def call_deepface(self, image1, image2, deepFace):
    result = DeepFace.verify(
        image1, image2,
        model_name=selected_model,
        distance_metric=selected_metric,
        detector_backend=selected_backend,
        enforce_detection=enforce,
        align=align
    )
    return result
```

### 5.6 FaceMatchingAWSModel - AWS Rekognition (`models/facematching_a_w_s_model.py`)

Cloud-based face matching using AWS Rekognition.

**Implementation:**
```python
class FaceMatchingAWSModel:
    def __init__(self):
        self.client = boto3.client("rekognition")
    
    def call_aws_compare_faces(self, source_file, target_file):
        response = self.client.compare_faces(
            SourceImage={"Bytes": source_bytes},
            TargetImage={"Bytes": target_bytes}
        )
        return response
```

**Response Structure:**
```python
{
    "FaceMatches": [
        {
            "Similarity": 99.5,
            "Face": {
                "BoundingBox": {...}
            }
        }
    ]
}
```

### 5.7 Supporting Models

**Aadhaar Model (`models/aadhaar_model.py`):**
- `get_photo(image)`: Extract photo region from Aadhaar front
- `process_name(text)`: Clean and extract name from OCR text

**PAN Model (`models/pan_model.py`):**
- `text_cleaner(text)`: Remove special characters and normalize text
- `filter_name(nameData)`: Extract name from OCR output
- `filter_father_name(fatherName)`: Extract father's name
- `filter_p_a_n_Number(panData)`: Extract PAN number using regex
- `filter_d_o_b(dobData)`: Extract date of birth

**Address Model (`models/process_address_model.py`):**
- `process_address(text)`: Parse address into components (address, pincode, state, district)



---

## 6. Data Models

Data models define the structure of API responses and internal data representations.

### 6.1 ResponseData (`data_models/responce_data.py`)

Standard API response wrapper used across all endpoints.

```python
@dataclass
class ResponseData:
    status: int          # 0 = success, -1 = error
    message: str = "Please Try Again"
    data: Any = None     # Extracted data payload
    devMsg: str = ""     # Developer-facing message
    code: str = ""       # Error code (e.g., "IIC", "IC")
```

**Success Response Example:**
```json
{
    "status": 0,
    "message": "Data retrieved successfully",
    "data": { ... },
    "devMsg": "WARNING:JSON response body will be changed soon",
    "code": ""
}
```

**Error Response Example:**
```json
{
    "status": -1,
    "message": "Please upload proper Aadhaar Bottom Front card.",
    "data": null,
    "devMsg": "Unable to classify Aadhaar Front.",
    "code": "IIC"
}
```

### 6.2 AadhaarDataModel (`data_models/aadhaar_data_models/`)

Base model for Aadhaar number fields with verification status.

```python
class AadhaarDataModel:
    confidence: float = 0.0    # Detection confidence
    text: str = ""             # Extracted Aadhaar number
    isVerified: bool = False   # Verhoeff checksum validation
```

### 6.3 AadhaarFrontModel

Complete data model for Aadhaar front side extraction.

```python
class AadhaarFrontModel:
    idType: str = ""           # "AADHAARFRONT"
    confidence: float = 0.0    # Overall confidence
    validated: bool = False    # Document validation status
    details: AaFrontDetailsModel
```

**AaFrontDetailsModel Structure:**
```python
class AaFrontDetailsModel:
    name: Attribute           # {confidence, text}
    gender: Attribute         # {confidence, text}
    DOB: Attribute            # {confidence, text}
    issueDate: Attribute      # {confidence, text}
    vid: Attribute            # {confidence, text}
    aadhaarNumber: AadhaarDataModel  # {confidence, text, isVerified}
    photo: Attribute          # {confidence}
```

**JSON Output:**
```json
{
    "idType": "AADHAARFRONT",
    "confidience": 0.95,
    "validate": true,
    "details": {
        "name": {"confidence": 0.92, "text": "JOHN DOE"},
        "gender": {"confidence": 0.98, "text": "MALE"},
        "aadhaarNumber": {"confidence": 0.96, "text": "123456789012", "isVerified": true},
        "issueDate": {"confidence": 0.89, "text": "01/01/2020"},
        "DOB": {"confidence": 0.94, "text": "15/08/1990"},
        "vid": {"confidence": 0.0, "text": ""},
        "photo": {"confidence": 0.99}
    }
}
```

### 6.4 AadhaarBackModel

Complete data model for Aadhaar back side extraction.

```python
class AadhaarBackModel:
    idType: str = ""           # "AADHAARBACK"
    confidence: float = 0.0
    validated: bool = False
    details: Details
```

**Details Structure:**
```python
class Details:
    address: AddressDataModel
    aadhaarDetails: AadhaarDataModel
```

**AddressDataModel:**
```python
class AddressDataModel:
    address: str = ""      # Full address
    pincode: str = ""      # 6-digit PIN code
    state: str = ""        # State name
    district: str = ""     # District name
    confidence: float = 0.0
```

**JSON Output:**
```json
{
    "idType": "AADHAARBACK",
    "confidence": 0.93,
    "validate": true,
    "details": {
        "address": {
            "address": "123 Main Street, City Name",
            "pincode": "110001",
            "state": "Delhi",
            "district": "New Delhi",
            "confidence": 0.91
        },
        "aadhaarNumber": {
            "confidence": 0.95,
            "text": "123456789012",
            "isVerified": true
        }
    }
}
```

### 6.5 PANDataModel (`data_models/p_a_n_data_models/`)

Data model for PAN card extraction.

```python
class PANDataModel:
    idType: str = ""           # "PAN"
    confidence: str = ""
    details: Details
```

**Details Structure:**
```python
class Details:
    pan: Attribute         # PAN number
    fatherName: Attribute  # Father's name
    name: Attribute        # Cardholder name
    dob: Attribute         # Date of birth
```

**JSON Output:**
```json
{
    "idType": "PAN",
    "confidence": 0.94,
    "details": {
        "pan": {"confidence": 0.98, "text": "ABCDE1234F"},
        "fatherName": {"confidence": 0.87, "text": "FATHER NAME"},
        "name": {"confidence": 0.92, "text": "JOHN DOE"},
        "DOB": {"confidence": 0.95, "text": "15/08/1990"}
    }
}
```

### 6.6 Data Model Class Diagram

```mermaid
classDiagram
    class ResponseData {
        +int status
        +str message
        +Any data
        +str devMsg
        +str code
    }
    
    class AadhaarDataModel {
        +float confidence
        +str text
        +bool isVerified
        +to_dict()
    }
    
    class Attribute {
        +float confidence
        +str text
        +to_dict()
    }
    
    class AadhaarFrontModel {
        +str idType
        +float confidence
        +bool validated
        +AaFrontDetailsModel details
        +to_dict()
    }
    
    class AadhaarBackModel {
        +str idType
        +float confidence
        +bool validated
        +Details details
        +to_dict()
    }
    
    class PANDataModel {
        +str idType
        +str confidence
        +Details details
        +to_dict()
    }
    
    class AddressDataModel {
        +str address
        +str pincode
        +str state
        +str district
        +float confidence
        +to_dict()
    }
    
    AadhaarFrontModel --> Attribute
    AadhaarFrontModel --> AadhaarDataModel
    AadhaarBackModel --> AadhaarDataModel
    AadhaarBackModel --> AddressDataModel
    PANDataModel --> Attribute
```



---

## 7. Request Flow Diagrams

### 7.1 Aadhaar Front OCR Request Flow

```mermaid
sequenceDiagram
    participant Client
    participant Blueprint as aadhaar_o_c_r_blueprint
    participant Factory as Controller Factory
    participant Controller as AadhaarFrontOCRController
    participant OCRBase as OCRController
    participant Classify as Classification Model
    participant Segment as Segmentation Model
    participant YOLO as YOLO Model
    participant OCR as TextExtractor
    participant GCP as Google Cloud Vision

    Client->>Blueprint: POST /aadhaarfrontextract
    Blueprint->>Blueprint: get_image() - Extract image from request
    Blueprint->>Factory: create_aadhaar_front_ocr_controller()
    Factory-->>Blueprint: AadhaarFrontOCRController instance
    
    Blueprint->>Controller: main(image, classification=True, segmentation=True)
    Controller->>OCRBase: load_image(image)
    OCRBase-->>Controller: PIL Image
    
    alt Classification Enabled
        Controller->>Classify: call_classification_model(image)
        Classify-->>Controller: class_id (1 = Aadhaar Front)
        alt Wrong Document Type
            Controller-->>Blueprint: ResponseData(status=-1, "Unable to classify")
            Blueprint-->>Client: 400 Error Response
        end
    end
    
    alt Segmentation Enabled
        Controller->>Segment: segment_image(image, class_id=0)
        Segment-->>Controller: cropped_image, confidence
        alt Segmentation Failed
            Controller-->>Blueprint: ResponseData(status=-1, "Segmentation Failed")
            Blueprint-->>Client: 400 Error Response
        end
    end
    
    Controller->>YOLO: model(source=cropped_image)
    YOLO-->>Controller: Detection results (boxes, labels, confidence)
    
    Controller->>Controller: process_results(results)
    Note over Controller: Extract bounding boxes for each field
    
    loop For each detected field
        Controller->>Controller: crop_image(cropped_img, bbox)
        Controller->>OCR: call_ocr_via_api(cutout_image)
        OCR->>GCP: text_detection(image)
        GCP-->>OCR: Extracted text
        OCR-->>Controller: Field text
        Controller->>Controller: Validate & store in data_model
    end
    
    Controller->>Controller: Validate Aadhaar number (Verhoeff checksum)
    Controller-->>Blueprint: ResponseData(status=0, data=extracted_data)
    Blueprint->>Blueprint: create_response(response)
    Blueprint-->>Client: 200 JSON Response
```

### 7.2 PAN OCR Request Flow

```mermaid
sequenceDiagram
    participant Client
    participant Blueprint as panocr_blueprint
    participant Factory as Controller Factory
    participant Controller as PANOCRController
    participant OCRBase as OCRController
    participant Classify as Classification Model
    participant Segment as Segmentation Model
    participant YOLO as YOLO Model
    participant OCR as TextExtractor
    participant GCP as Google Cloud Vision

    Client->>Blueprint: POST /panextract
    Blueprint->>Blueprint: get_image() - Extract image from request
    Blueprint->>Factory: create_pan_ocr_controller()
    Factory-->>Blueprint: PANOCRController instance
    
    Blueprint->>Controller: main(image, classification=True, segmentation=True)
    Controller->>OCRBase: load_image(image)
    OCRBase-->>Controller: PIL Image
    
    alt Classification Enabled
        Controller->>Classify: call_classification_model(image)
        Classify-->>Controller: class_id (2 = PAN)
        alt Wrong Document Type
            Controller-->>Blueprint: ResponseData(status=-1, "Unable to classify PAN")
            Blueprint-->>Client: 400 Error Response
        end
    end
    
    alt Segmentation Enabled
        Controller->>Segment: segment_image(image, class_id=1)
        Segment-->>Controller: cropped_image, confidence
    end
    
    Controller->>YOLO: pan_model(source=cropped_image)
    YOLO-->>Controller: Detection results
    
    Controller->>Controller: process_results(results)
    
    loop For each field (DOB, Father Name, Name, PAN Number)
        Controller->>Controller: crop_image(cropped_img, bbox)
        Controller->>OCR: call_GCP(cutout_image)
        OCR->>GCP: text_detection(image)
        GCP-->>OCR: Extracted text
        OCR-->>Controller: Field text
        Controller->>Controller: Apply filter (filter_name, filter_d_o_b, etc.)
    end
    
    Controller->>Controller: Validate PAN format (regex)
    Controller-->>Blueprint: ResponseData(status=0, data=extracted_data)
    Blueprint-->>Client: 200 JSON Response
```

### 7.3 Face Matching Request Flow

```mermaid
sequenceDiagram
    participant Client
    participant Blueprint as facematching_blueprint
    participant Controller as FaceMatchingController
    participant Loader as ImageLoader
    participant AadhaarModel as aadhaar_model
    participant DeepFace as FaceMatchingModel
    participant AWS as FaceMatchingAWSModel
    participant Rekognition as AWS Rekognition

    Client->>Blueprint: POST /aadhaarfacematch
    Blueprint->>Blueprint: get_image(image1), get_image(image2)
    Blueprint->>Controller: verify(image1, image2)
    
    Controller->>Controller: Validate URL/Base64 format
    alt Invalid Input
        Controller-->>Blueprint: ResponseData(status=-1, code="IIC")
        Blueprint-->>Client: 400 Error Response
    end
    
    par Parallel Image Loading
        Controller->>Loader: load_image(image1)
        Loader-->>Controller: PIL Image 1
    and
        Controller->>AadhaarModel: get_photo(image2)
        Note over AadhaarModel: Extract face from Aadhaar
        AadhaarModel-->>Controller: Cropped face image
    end
    
    alt useAWS != True
        Controller->>DeepFace: call_deepface(img1, img2)
        DeepFace-->>Controller: {verified, distance, model}
        
        alt DeepFace returns verified=False OR Timeout
            Controller->>AWS: call_aws_compare_faces(img1, img2)
            AWS->>Rekognition: compare_faces()
            Rekognition-->>AWS: FaceMatches response
            AWS-->>Controller: {verified, confidence}
        end
    else useAWS == True
        Controller->>AWS: call_aws_compare_faces(img1, img2)
        AWS->>Rekognition: compare_faces()
        Rekognition-->>AWS: FaceMatches response
        AWS-->>Controller: {verified, confidence}
    end
    
    Controller-->>Blueprint: ResponseData(status=0, data={verified, confidence})
    Blueprint-->>Client: 200 JSON Response
```

### 7.4 Aadhaar Masking Request Flow

```mermaid
sequenceDiagram
    participant Client
    participant Blueprint as aadhaar_o_c_r_blueprint
    participant Controller as AadhaarMaskingController
    participant YOLO as YOLO Model
    participant Masker as Image Masker

    Client->>Blueprint: POST /aadhaarmasking
    Blueprint->>Blueprint: get_image(imageUrl)
    Blueprint->>Controller: get_aadhaar_masking(image)
    
    Controller->>YOLO: Detect Aadhaar number region
    YOLO-->>Controller: Bounding box coordinates
    
    Controller->>Masker: Apply mask to Aadhaar number
    Masker-->>Controller: Masked image
    
    Controller-->>Blueprint: ResponseData(status=0, data=masked_image_base64)
    Blueprint-->>Client: 200 JSON Response
```



---

## 8. Error Handling

### 8.1 Error Response Structure

All errors follow the standard `ResponseData` format:

```json
{
    "status": -1,
    "message": "User-friendly error message",
    "data": null,
    "devMsg": "Technical error details for debugging",
    "code": "ERROR_CODE"
}
```

### 8.2 Error Codes

| Code | Name | Description | HTTP Status |
|------|------|-------------|-------------|
| `IIC` | Invalid Input/Image Content | Input image is invalid, corrupted, or unsupported format | 400 |
| `IC` | Internal/Processing Error | General processing error during face matching or OCR | 400 |
| - | Classification Error | Document type doesn't match expected type | 400 |
| - | Segmentation Error | Failed to isolate document from image | 400 |
| - | Detection Error | No fields detected on document | 400 |

### 8.3 Error Categories

#### Input Validation Errors

| Error | devMsg | message | Trigger |
|-------|--------|---------|---------|
| Invalid Image | "Invalid input: Inputs should be either Base64 or Url" | - | URL/Base64 validation fails |
| Invalid Request | "Invalid request" | - | Missing image in request |
| Empty JSON | "empty input set passed" | - | Empty JSON body |

#### Classification Errors

| Document | devMsg | message |
|----------|--------|---------|
| Aadhaar Front | "Unable to classify Aadhaar Front." | "Please upload proper Aadhaar Bottom Front card." |
| Aadhaar Back | "Unable to classify Aadhaar Back." | "Please upload proper Aadhaar Bottom Back card." |
| PAN | "Unable to classify PAN." | "Please upload proper PAN card." |

#### Processing Errors

| Error | devMsg | message |
|-------|--------|---------|
| Segmentation Failed | "Segementation/Image Cropping Failed" | "Please Try Again" |
| No Detection | "No detection were found" | "No information was found in the image. Please Try again." |
| Image Load Error | Exception message | - |

### 8.4 HTTP Error Handlers (`app/errors.py`)

Global error handlers registered via the `errors_bp` blueprint:

```python
@errors_bp.app_errorhandler(404)
def not_found_error(error):
    return jsonify(ResponseData(
        status=-1,
        devMsg=str(error),
        message="The Path which you are trying to access dosent exist"
    )), 404

@errors_bp.app_errorhandler(405)
def method_not_allowed(error):
    return jsonify(ResponseData(
        status=-1,
        devMsg=str(error),
        message="You are not meant to use like this."
    )), 405

@errors_bp.app_errorhandler(500)
def internal_error(error):
    return jsonify(ResponseData(
        status=-1,
        devMsg=str(error)
    )), 500

@errors_bp.app_errorhandler(RequestTimeoutError)
def request_timeout(e):
    return jsonify(e.to_dict()), e.status_code
```

### 8.5 Custom Exceptions

#### RequestTimeoutError (`app/blueprints/request_timeout_error.py`)

Raised when request processing exceeds timeout threshold (10 seconds).

```python
class RequestTimeoutError(Exception):
    status_code = 408
    
    def __init__(self, payload=None):
        self.payload = payload
    
    def to_dict(self):
        return self.payload
```

#### InvalidRequestError (`app/blueprints/invalid_request_error.py`)

Raised when request format is invalid.

### 8.6 Error Flow Diagram

```mermaid
flowchart TD
    A[Request Received] --> B{Valid Image?}
    B -->|No| C[Return IIC Error]
    B -->|Yes| D{Classification Enabled?}
    
    D -->|Yes| E{Correct Document Type?}
    E -->|No| F[Return Classification Error]
    E -->|Yes| G{Segmentation Enabled?}
    D -->|No| G
    
    G -->|Yes| H{Segmentation Success?}
    H -->|No| I[Return Segmentation Error]
    H -->|Yes| J[Run YOLO Detection]
    G -->|No| J
    
    J --> K{Fields Detected?}
    K -->|No| L[Return Detection Error]
    K -->|Yes| M[Extract Text via OCR]
    
    M --> N{OCR Success?}
    N -->|No| O[Return Processing Error]
    N -->|Yes| P[Return Success Response]
    
    C --> Q[HTTP 400]
    F --> Q
    I --> Q
    L --> Q
    O --> Q
    P --> R[HTTP 200]
```

### 8.7 Logging

The application uses Python's built-in logging module configured in `loggertest.py`.

**Log Levels:**
- `DEBUG`: Detailed processing information
- `INFO`: Request/response logging, successful operations
- `WARNING`: Non-critical issues, deprecated usage
- `ERROR`: Processing failures, exceptions

**Log Output:**
- Console output (development)
- File output: `logs/app.log`

**Log Download:**
- Endpoint: `GET /getLogs`
- Returns: ZIP archive of log files

---

## Appendix

### A. Configuration Files

| File | Purpose |
|------|---------|
| `app/config.py` | Flask configuration (dev/prod) |
| `utils/constants.py` | Model paths, string constants |
| `states.json` | Indian states data for address parsing |

### B. External Dependencies

| Service | Purpose | Configuration |
|---------|---------|---------------|
| Google Cloud Vision | OCR text extraction | Service account credentials via `GOOGLE_APPLICATION_CREDENTIALS` |
| AWS Rekognition | Face comparison | AWS credentials via boto3 default chain |
| Internal OCR API | Alternative OCR | Endpoint: `http://172.16.3.215:8080/isuocr` |

### C. Model Weight Files

All model weights are stored in the `weights/` directory:

```
weights/
├── best.pt                    # Aadhaar Front detection
├── best2.pt                   # Aadhaar Back detection
├── best3.pt                   # PAN detection
├── segementation_weights.pt   # Document segmentation
├── classification.pt          # Document classification
└── passport_weights.pt        # Passport detection (future)
```

