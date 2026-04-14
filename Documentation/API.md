# KYC-API Reference

Complete API documentation is available in the [OpenAPI Specification](../openapi/kyc-api.yaml).

## Base URL

- **Local**: `http://localhost:5000`
- **Docker**: `http://localhost:5000`
- **Lambda**: `https://{api-id}.execute-api.{region}.amazonaws.com/{stage}`

## Authentication

Currently, the API does not require authentication. Use the `X-Client-ID` header for rate limiting and tracking.

## Endpoints

### Health

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Liveness check |
| `/ready` | GET | Readiness check |
| `/getLogs` | GET | Download logs (ZIP) |

### Aadhaar OCR

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/aadhaarfrontextract` | POST | Extract Aadhaar front data |
| `/aadhaarbackextract` | POST | Extract Aadhaar back data |
| `/aadhaarmasking` | POST | Mask Aadhaar number |

### PAN OCR

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/panextract` | POST | Extract PAN card data |

### Face Matching

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/aadhaarfacematch` | POST | Compare faces (DeepFace) |
| `/manual/aadhaarFaceMatch` | POST | Compare faces (configurable) |

## Request Format

### OCR Endpoints

```json
{
  "image": "<base64_or_url>",
  "classification": true,
  "segmentation": true
}
```

### Face Matching

```json
{
  "image1": "<base64_or_url>",
  "image2": "<base64_or_url>"
}
```

## Response Format

### Success

```json
{
  "status": 0,
  "message": "Success",
  "data": { ... }
}
```

### Error

```json
{
  "status": -1,
  "code": "E001",
  "message": "Error description"
}
```

## Error Codes

| Code | Description |
|------|-------------|
| E001 | Invalid image format |
| E002 | Invalid document type |
| E003 | Validation failed |
| E100 | Model inference failed |
| E101 | OCR service failed |
| E102 | Face matching failed |
| E200 | External service timeout |
| E201 | Rate limit exceeded |

## Rate Limiting

- Default: 60 requests per minute per client
- Header: `X-Client-ID` (optional, defaults to IP)
- Response: `429 Too Many Requests` with `Retry-After` header

## Examples

### Extract Aadhaar Front

```bash
curl -X POST http://localhost:5000/aadhaarfrontextract \
  -H "Content-Type: application/json" \
  -H "X-Client-ID: my-app" \
  -d '{
    "image": "data:image/jpeg;base64,/9j/4AAQ...",
    "classification": true,
    "segmentation": true
  }'
```

### Face Matching

```bash
curl -X POST http://localhost:5000/aadhaarfacematch \
  -H "Content-Type: application/json" \
  -d '{
    "image1": "https://example.com/photo1.jpg",
    "image2": "https://example.com/photo2.jpg"
  }'
```

### Health Check

```bash
curl http://localhost:5000/health
# {"status": "healthy"}

curl http://localhost:5000/ready
# {"status": "ready", "components": {...}}
```
