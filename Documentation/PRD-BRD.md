# Product Requirements Document / Business Requirements Document

## KYC-API System

---

## 1. Executive Summary

The KYC-API is an automated Know Your Customer (KYC) verification system designed to streamline identity document processing for Indian identity documents. The system provides OCR (Optical Character Recognition) capabilities for Aadhaar cards and PAN cards, along with face matching functionality to verify user identity against document photographs.

This API-based solution enables organizations to automate their KYC onboarding workflows, reducing manual verification effort while maintaining high accuracy and compliance with regulatory requirements.

---

## 2. Business Problem Statement

### 2.1 Current Challenges

Organizations conducting KYC verification face several challenges with manual document processing:

| Challenge | Impact |
|-----------|--------|
| **Manual Data Entry** | Time-consuming process requiring human operators to manually transcribe information from identity documents |
| **Human Error** | Transcription mistakes lead to data quality issues and compliance risks |
| **Scalability Limitations** | Manual processes cannot efficiently handle high volumes of KYC requests |
| **Inconsistent Processing** | Different operators may interpret documents differently, leading to inconsistent data extraction |
| **Slow Turnaround** | Manual verification creates bottlenecks in customer onboarding workflows |
| **High Operational Costs** | Significant labor costs associated with manual document processing teams |

### 2.2 Solution Overview

The KYC-API addresses these challenges by providing:

- **Automated OCR extraction** from Aadhaar and PAN card images
- **AI-powered face matching** to verify identity against document photographs
- **Privacy-compliant masking** of sensitive Aadhaar numbers
- **RESTful API interface** for easy integration with existing systems
- **Confidence scoring** to indicate extraction reliability



---

## 3. Target Users

### 3.1 Primary Users

| User Type | Description | Key Needs |
|-----------|-------------|-----------|
| **Financial Institutions** | Banks, NBFCs, and credit unions requiring KYC compliance | Regulatory compliance, high accuracy, audit trails |
| **Fintech Companies** | Digital lending platforms, payment apps, investment platforms | Fast onboarding, API integration, scalability |
| **Insurance Companies** | Life and general insurance providers | Identity verification, fraud prevention |
| **Telecom Operators** | Mobile service providers requiring subscriber verification | High volume processing, quick turnaround |
| **E-commerce Platforms** | Online marketplaces requiring seller/buyer verification | Seamless integration, user experience |

### 3.2 Secondary Users

- **System Integrators** - Technical teams integrating KYC-API into existing workflows
- **Compliance Officers** - Personnel monitoring KYC verification accuracy and compliance
- **DevOps Teams** - Teams responsible for deploying and maintaining the API infrastructure

---

## 4. Use Cases

### Use Case 1: Customer Onboarding KYC

**Actor:** Financial Institution / Fintech Application

**Flow:**
1. Customer uploads Aadhaar card (front and back) images
2. System extracts personal details (name, DOB, address, Aadhaar number)
3. Customer uploads a selfie photograph
4. System performs face matching between selfie and Aadhaar photo
5. Verification result returned with confidence scores

**Success Criteria:** Accurate extraction of all fields with >90% confidence, successful face match verification

### Use Case 2: PAN Card Verification

**Actor:** Tax Filing Platform / Investment Platform

**Flow:**
1. User uploads PAN card image
2. System extracts PAN number, name, father's name, and date of birth
3. Extracted data validated against expected format
4. Results returned with field-level confidence scores

**Success Criteria:** Accurate PAN number extraction, correct name parsing

### Use Case 3: Aadhaar Masking for Compliance

**Actor:** Organization storing Aadhaar documents

**Flow:**
1. Organization submits Aadhaar card image
2. System masks the Aadhaar number (showing only last 4 digits)
3. Masked image returned for compliant storage

**Success Criteria:** Complete masking of sensitive digits while preserving document readability

### Use Case 4: Identity Verification with Face Match

**Actor:** Digital Lending Platform

**Flow:**
1. Platform submits two images (document photo and live selfie)
2. System compares facial features using AI models
3. Verification result returned with similarity score
4. Platform makes approval decision based on match result

**Success Criteria:** Accurate face matching with low false positive/negative rates


---

## 5. Feature Specifications

### 5.1 Aadhaar Card OCR - Front Side

**Endpoint:** `POST /aadhaarfrontextract`

**Description:** Extracts personal information from the front side of an Aadhaar card.

**Extracted Fields:**

| Field | Description | Data Type |
|-------|-------------|-----------|
| `name` | Full name of the cardholder | String |
| `gender` | Gender (Male/Female/Other) | String |
| `DOB` | Date of Birth | String (DD/MM/YYYY) |
| `aadhaarNumber` | 12-digit Aadhaar number | String |
| `vid` | Virtual ID (if present) | String |
| `issueDate` | Card issue date | String |
| `photo` | Extracted face photograph | Base64 encoded image |

**Response Includes:**
- Field-level confidence scores (0.0 - 1.0)
- Overall document confidence
- Aadhaar number validation status
- Document type identification

---

### 5.2 Aadhaar Card OCR - Back Side

**Endpoint:** `POST /aadhaarbackextract`

**Description:** Extracts address information from the back side of an Aadhaar card.

**Extracted Fields:**

| Field | Description | Data Type |
|-------|-------------|-----------|
| `address` | Full address text | String |
| `district` | District name | String |
| `state` | State name | String |
| `pincode` | 6-digit PIN code | String |
| `aadhaarNumber` | 12-digit Aadhaar number (from QR/text) | String |

**Response Includes:**
- Address parsing with structured components
- Confidence score for address extraction
- Aadhaar number validation

---

### 5.3 PAN Card OCR

**Endpoint:** `POST /panextract`

**Description:** Extracts information from a PAN (Permanent Account Number) card.

**Extracted Fields:**

| Field | Description | Data Type |
|-------|-------------|-----------|
| `pan` | 10-character PAN number | String |
| `name` | Name of the cardholder | String |
| `fatherName` | Father's name | String |
| `DOB` | Date of Birth | String |

**Response Includes:**
- Field-level confidence scores
- PAN format validation
- Document type identification

---

### 5.4 Face Matching

**Endpoints:**
- `POST /aadhaarfacematch` - Standard face matching
- `POST /kotakAadhaarFaceMatch` - Face matching with AWS Rekognition
- `POST /manual/aadhaarFaceMatch` - Manual configuration face matching

**Description:** Compares two face images to verify if they belong to the same person.

**Capabilities:**

| Feature | Description |
|---------|-------------|
| **DeepFace Integration** | Uses Dlib model for face verification |
| **AWS Rekognition** | Optional cloud-based face comparison |
| **Configurable Parameters** | Model selection, detection backend, alignment options |
| **Similarity Scoring** | Returns match confidence percentage |

**Supported Models:**
- Dlib (default)
- VGG-Face, Facenet, ArcFace (configurable)

**Detection Backends:**
- Dlib (default)
- OpenCV, MTCNN, RetinaFace (configurable)

**Response Includes:**
- Verification result (true/false)
- Similarity score
- Model and metric used
- Face detection confidence

---

### 5.5 Aadhaar Masking

**Endpoint:** `POST /aadhaarmasking`

**Description:** Masks the Aadhaar number on a card image for privacy compliance.

**Functionality:**
- Detects Aadhaar number location on the card
- Masks first 8 digits, leaving last 4 visible (XXXX-XXXX-1234)
- Returns masked image as base64 encoded JPEG

**Use Case:** Compliance with UIDAI guidelines for Aadhaar storage and display

**Response Includes:**
- Masked image (base64 encoded)
- Processing status
- Error details if masking fails


---

## 6. Success Metrics

### 6.1 Accuracy Metrics

| Metric | Target | Description |
|--------|--------|-------------|
| **OCR Field Accuracy** | ≥95% | Percentage of correctly extracted text fields |
| **Aadhaar Number Accuracy** | ≥99% | Correct extraction of 12-digit Aadhaar numbers |
| **PAN Number Accuracy** | ≥99% | Correct extraction of 10-character PAN numbers |
| **Face Match True Positive Rate** | ≥95% | Correctly identifying matching faces |
| **Face Match False Positive Rate** | ≤2% | Incorrectly matching different individuals |
| **Address Parsing Accuracy** | ≥90% | Correct extraction of address components |

### 6.2 Performance Metrics

| Metric | Target | Description |
|--------|--------|-------------|
| **OCR Response Time** | <10 seconds | End-to-end processing time for document OCR |
| **Face Match Response Time** | <5 seconds | Time to complete face comparison |
| **Masking Response Time** | <3 seconds | Time to mask and return image |
| **API Availability** | ≥99.5% | System uptime percentage |
| **Concurrent Request Handling** | 50+ requests | Simultaneous request processing capacity |

### 6.3 Quality Metrics

| Metric | Target | Description |
|--------|--------|-------------|
| **Confidence Score Reliability** | High correlation | Confidence scores accurately reflect extraction quality |
| **Error Rate** | <5% | Percentage of requests resulting in processing errors |
| **Document Type Detection** | ≥98% | Correct identification of document type |

### 6.4 Business Metrics

| Metric | Target | Description |
|--------|--------|-------------|
| **Manual Review Reduction** | 80% | Reduction in documents requiring manual verification |
| **Onboarding Time Reduction** | 70% | Decrease in customer onboarding duration |
| **Cost per Verification** | 50% reduction | Compared to manual verification costs |

---

## 7. Constraints and Assumptions

### 7.1 Constraints

- **Image Quality:** System performance depends on input image quality (minimum 300 DPI recommended)
- **Document Formats:** Only supports standard Indian Aadhaar and PAN card formats
- **Language:** Primary support for English text; Hindi text extraction may have reduced accuracy
- **Network Dependency:** AWS Rekognition features require internet connectivity

### 7.2 Assumptions

- Input images are photographs of genuine identity documents
- Documents are not significantly damaged, folded, or obscured
- Face images for matching have adequate lighting and frontal orientation
- API consumers handle rate limiting and retry logic appropriately

---

## 8. Compliance Considerations

- **UIDAI Guidelines:** Aadhaar masking feature supports compliance with UIDAI storage requirements
- **Data Privacy:** API does not store processed documents or extracted data
- **Audit Logging:** Request logging available for compliance audit trails

---

*Document Version: 1.0*
*Last Updated: January 2026*
