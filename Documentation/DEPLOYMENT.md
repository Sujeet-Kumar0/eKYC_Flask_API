# KYC-API Deployment Guide

This guide covers deployment options for the KYC-API service.

## Deployment Options

| Environment | Use Case | Scaling |
|-------------|----------|---------|
| Local | Development, debugging | Single process |
| Docker | Staging, production | Horizontal (replicas) |
| AWS Lambda | Serverless production | Auto-scaling |

## Local Development

### Prerequisites

- Python 3.11+
- Poetry 1.8+
- Google Cloud credentials
- Model weights

### Setup

```bash
# Install dependencies
poetry install

# Set environment variables
export GOOGLE_APPLICATION_CREDENTIALS=/path/to/credentials.json
export ENVIRONMENT=development
export LOG_LEVEL=DEBUG

# Run development server
poetry run flask run --reload --port 5000
```

### Configuration

Create a `.env` file for local configuration:

```env
ENVIRONMENT=development
DEBUG=true
LOG_LEVEL=DEBUG
HOST=0.0.0.0
PORT=5000
```

## Docker Deployment

### Prerequisites

- Docker 20.10+
- Docker Compose 2.0+
- Model weights directory
- GCP credentials file

### Build and Run

```bash
# Navigate to docker directory
cd docker

# Build and start
docker-compose up --build

# Run in background
docker-compose up -d

# View logs
docker-compose logs -f kyc-api

# Stop
docker-compose down
```

### Configuration

Edit `docker/docker-compose.yml` or use environment variables:

```bash
# Override configuration
WORKERS=4 THREADS=8 docker-compose up
```

### Volume Mounts

| Volume | Purpose | Required |
|--------|---------|----------|
| `./weights:/app/weights:ro` | Model weights | Yes |
| `./secrets:/app/secrets:ro` | GCP credentials | Yes |
| `kyc-logs:/app/logs` | Application logs | No |

### Health Checks

Docker Compose includes health checks:

```yaml
healthcheck:
  test: ["CMD", "curl", "-f", "http://localhost:5000/health"]
  interval: 30s
  timeout: 10s
  retries: 3
  start_period: 60s
```

### Resource Limits

Configure resource limits in docker-compose.yml:

```yaml
deploy:
  resources:
    limits:
      cpus: "4"
      memory: 4G
    reservations:
      cpus: "1"
      memory: 2G
```

## AWS Lambda Deployment

### Prerequisites

- AWS CLI configured
- AWS CDK 2.x installed
- Docker (for building Lambda image)
- AWS account with appropriate permissions

### CDK Setup

```bash
# Install CDK
npm install -g aws-cdk

# Navigate to infra directory
cd infra

# Install Python dependencies
pip install -r requirements.txt

# Bootstrap CDK (first time only)
cdk bootstrap
```

### Deploy

```bash
# Deploy to development
cdk deploy --context environment=development

# Deploy to production
cdk deploy --context environment=production

# Deploy with specific region
CDK_DEFAULT_REGION=us-east-1 cdk deploy
```

### Configuration

Environment-specific settings in `infra/app.py`:

| Environment | Memory | Timeout | Log Retention |
|-------------|--------|---------|---------------|
| development | 2048 MB | 60s | 3 days |
| staging | 3008 MB | 60s | 7 days |
| production | 3008 MB | 60s | 30 days |

### Lambda-Specific Considerations

1. **Cold Start**: First invocation loads ML models (~10-30s)
2. **Container Reuse**: Subsequent invocations reuse loaded models
3. **Memory**: 3008 MB recommended for ML workloads
4. **Timeout**: 60s default, adjust based on workload

### Monitoring

Lambda metrics available in CloudWatch:

- Invocations
- Duration
- Errors
- Throttles
- ConcurrentExecutions

## CI/CD Pipeline

### GitHub Actions

The CI pipeline (`.github/workflows/ci.yml`) includes:

1. **Lint & Format**: ruff, black, import-linter
2. **Type Check**: mypy
3. **Unit Tests**: pytest with coverage
4. **Security Scan**: pip-audit, safety, bandit
5. **Profiling**: Memory and latency checks

### Deployment Workflow

```
Push to main
    │
    ▼
CI Pipeline (lint, test, security)
    │
    ▼
Build Docker Image
    │
    ▼
Push to ECR
    │
    ▼
CDK Deploy to Lambda
```

## Environment Variables

### Required

| Variable | Description |
|----------|-------------|
| `GOOGLE_APPLICATION_CREDENTIALS` | Path to GCP credentials |
| `AWS_REGION` | AWS region for Rekognition |

### Optional

| Variable | Default | Description |
|----------|---------|-------------|
| `ENVIRONMENT` | development | Deployment environment |
| `LOG_LEVEL` | INFO | Logging level |
| `WORKERS` | 2 | Gunicorn workers |
| `THREADS` | 6 | Threads per worker |
| `REQUEST_TIMEOUT` | 60 | Request timeout (seconds) |
| `RATE_LIMIT_RPM` | 60 | Rate limit (requests/minute) |
| `MAX_IMAGE_SIZE_MB` | 10 | Maximum image size |
| `ENABLE_CORS` | false | Enable CORS |

## Troubleshooting

### Common Issues

**Model Loading Fails**
- Verify model weights exist at configured paths
- Check file permissions
- Ensure sufficient memory

**GCP Vision Errors**
- Verify credentials file path
- Check API is enabled in GCP Console
- Verify network connectivity

**Lambda Timeout**
- Increase timeout in CDK stack
- Optimize model loading
- Check for memory constraints

**Rate Limiting**
- Adjust `RATE_LIMIT_RPM` configuration
- Check client-id header is set

### Logs

**Local/Docker**
```bash
# View logs
tail -f logs/app.log

# Download logs
curl http://localhost:5000/getLogs -o logs.zip
```

**Lambda**
```bash
# View CloudWatch logs
aws logs tail /aws/lambda/kyc-api-production --follow
```

## Rollback

### Docker

```bash
# Roll back to previous image
docker-compose down
docker tag kyc-api:previous kyc-api:latest
docker-compose up -d
```

### Lambda

```bash
# Roll back to previous version
aws lambda update-function-code \
  --function-name kyc-api-production \
  --image-uri <previous-image-uri>
```

Or redeploy with CDK:

```bash
git checkout <previous-commit>
cdk deploy
```
