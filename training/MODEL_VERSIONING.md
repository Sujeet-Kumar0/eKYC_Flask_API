# Model Versioning Strategy

This document describes the model versioning and initialization strategy for KYC-API ML models.

## Versioning Scheme

Models follow semantic versioning: `v{MAJOR}.{MINOR}`

- **MAJOR**: Breaking changes (different architecture, incompatible outputs)
- **MINOR**: Improvements (better accuracy, same interface)

### Directory Structure

```
models/
├── aadhaar_front/
│   ├── v1.0/
│   │   ├── best.pt
│   │   └── metadata.json
│   └── v1.1/
│       ├── best.pt
│       └── metadata.json
├── aadhaar_back/
│   └── v1.0/
│       └── best.pt
├── pan/
│   └── v1.0/
│       └── best.pt
├── classification/
│   └── v1.0/
│       └── best.pt
└── segmentation/
    └── v1.0/
        └── best.pt
```

### Metadata File

Each model version includes a `metadata.json`:

```json
{
  "name": "aadhaar_front",
  "version": "1.0",
  "created_at": "2024-01-15T10:30:00Z",
  "training_epochs": 100,
  "training_dataset": "aadhaar_front_v2",
  "metrics": {
    "mAP50": 0.95,
    "mAP50-95": 0.82,
    "precision": 0.94,
    "recall": 0.91
  },
  "classes": ["name", "dob", "gender", "aadhaar_number", "photo", "vid"],
  "input_size": 640,
  "framework": "ultralytics",
  "framework_version": "8.3.0"
}
```

## Model Initialization Strategy

### Startup Loading

Models are loaded **once at application startup** and reused across all requests:

```python
# ModelRegistry singleton loads all models at startup
registry = ModelRegistry()
registry.initialize(settings)  # Called once

# All requests use pre-loaded models
model = registry.get_model("aadhaar_front")  # No loading, instant access
```

### Benefits

1. **Predictable Latency**: First request has same latency as subsequent requests
2. **Fail-Fast**: Missing/corrupt models detected immediately at startup
3. **Memory Efficiency**: Single model instance shared across all requests
4. **Lambda Optimization**: Container reuse keeps models warm

### Environment-Specific Behavior

| Environment | Loading Strategy | Notes |
|-------------|-----------------|-------|
| Local Dev | Startup | All models loaded when Flask starts |
| Docker | Startup | Models loaded in Gunicorn master process |
| Lambda | Cold Start | Models loaded once per container lifecycle |

## Version Transitions

### Graceful Transition

For production deployments, use blue-green or canary deployments:

1. Deploy new version alongside old
2. Route percentage of traffic to new version
3. Monitor metrics
4. Gradually increase traffic to new version
5. Decommission old version

### Configuration

Model versions are configured via environment variables:

```bash
# Specify exact versions
AADHAAR_FRONT_WEIGHTS=models/aadhaar_front/v1.1/best.pt
AADHAAR_BACK_WEIGHTS=models/aadhaar_back/v1.0/best.pt
PAN_WEIGHTS=models/pan/v1.0/best.pt
```

Or use "latest" symlinks:

```bash
# Use latest versions
AADHAAR_FRONT_WEIGHTS=models/aadhaar_front/latest/best.pt
```

## Model Storage

### Development

Models stored locally in `training/models/` directory.

### Production

Models stored in cloud storage and downloaded at deployment:

- **AWS S3**: `s3://kyc-api-models/{model_name}/v{version}/best.pt`
- **HuggingFace Hub**: `huggingface.co/org/kyc-models`

### Docker Images

For containerized deployments, models can be:

1. **Baked into image**: Larger image, faster cold start
2. **Downloaded at startup**: Smaller image, slower cold start
3. **Mounted as volume**: Flexible, requires external storage

## Rollback Procedure

If a new model version causes issues:

1. Update configuration to previous version
2. Restart application/redeploy
3. Investigate issues with new version
4. Fix and re-release

```bash
# Rollback example
export AADHAAR_FRONT_WEIGHTS=models/aadhaar_front/v1.0/best.pt
# Restart application
```

## Monitoring

Track model performance in production:

- **Inference time**: Per-model latency
- **Confidence scores**: Distribution of prediction confidence
- **Error rates**: Failed inferences per model
- **Memory usage**: Per-model memory footprint
