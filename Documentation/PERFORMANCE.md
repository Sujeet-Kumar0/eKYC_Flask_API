# KYC-API Performance Baselines

This document records baseline performance metrics for the KYC-API service.

## Latency Baselines

### Endpoint Latency (milliseconds)

| Endpoint | P50 | P95 | P99 | Max |
|----------|-----|-----|-----|-----|
| `/aadhaarfrontextract` | 500 | 1500 | 3000 | 5000 |
| `/aadhaarbackextract` | 500 | 1500 | 3000 | 5000 |
| `/panextract` | 400 | 1200 | 2500 | 4000 |
| `/aadhaarfacematch` | 800 | 2000 | 4000 | 6000 |
| `/aadhaarmasking` | 300 | 800 | 1500 | 3000 |
| `/health` | 5 | 10 | 20 | 50 |
| `/ready` | 10 | 20 | 50 | 100 |

### Model Inference Time (milliseconds)

| Model | Average | Max |
|-------|---------|-----|
| Aadhaar Front Detection | 150 | 200 |
| Aadhaar Back Detection | 150 | 200 |
| PAN Detection | 120 | 150 |
| Classification | 80 | 100 |
| Segmentation | 120 | 150 |
| Face Matching (DeepFace) | 500 | 800 |
| Face Matching (Rekognition) | 300 | 500 |

## Memory Baselines

### Startup Memory

| Component | Memory (MB) |
|-----------|-------------|
| Base Application | 200 |
| All Models Loaded | 1500 |
| Total at Startup | 1700 |

### Per-Request Memory

| Endpoint | Delta (MB) | Peak (MB) |
|----------|------------|-----------|
| `/aadhaarfrontextract` | 50-100 | 200 |
| `/aadhaarbackextract` | 50-100 | 200 |
| `/panextract` | 40-80 | 150 |
| `/aadhaarfacematch` | 100-200 | 300 |
| `/aadhaarmasking` | 30-60 | 100 |

### Memory Limits

| Environment | Recommended | Minimum |
|-------------|-------------|---------|
| Local | 4 GB | 2 GB |
| Docker | 4 GB | 3 GB |
| Lambda | 3008 MB | 2048 MB |

## Throughput Baselines

### Requests Per Second (single instance)

| Configuration | RPS |
|---------------|-----|
| 1 worker, 1 thread | 2-3 |
| 2 workers, 6 threads | 8-12 |
| 4 workers, 6 threads | 15-20 |

### Concurrent Requests

| Limit | Recommended |
|-------|-------------|
| Max Concurrent | 100 |
| Queue Size | 50 |

## Cold Start Times

### Lambda Cold Start

| Component | Time (ms) |
|-----------|-----------|
| Container Init | 2000-3000 |
| Python Runtime | 500-1000 |
| Model Loading | 8000-15000 |
| Total Cold Start | 10000-20000 |

### Docker Cold Start

| Component | Time (ms) |
|-----------|-----------|
| Container Start | 1000-2000 |
| Model Loading | 5000-10000 |
| Total | 6000-12000 |

## Profiling Gates

### CI/CD Thresholds

The CI pipeline enforces these thresholds:

```python
PERFORMANCE_BASELINES = {
    "endpoints": {
        "/aadhaarfrontextract": {
            "p95_latency_ms": 1500,
            "max_memory_mb": 512,
        },
        "/panextract": {
            "p95_latency_ms": 1200,
            "max_memory_mb": 400,
        },
    },
    "memory": {
        "startup_max_mb": 2048,
        "per_request_delta_mb": 100,
        "leak_threshold_mb": 50,
    }
}
```

### Memory Leak Detection

- Run 100 iterations
- Check memory growth < 50 MB
- Fail CI if threshold exceeded

## Optimization Recommendations

### Latency Optimization

1. **Model Loading**: Load models at startup, not per-request
2. **Image Preprocessing**: Resize large images before processing
3. **Parallel Processing**: Use thread pools for I/O operations
4. **Caching**: Cache classification results for repeated images

### Memory Optimization

1. **Cleanup**: Explicitly delete large objects after use
2. **CUDA Cache**: Clear CUDA cache after GPU operations
3. **Garbage Collection**: Force GC after heavy operations
4. **Image Buffers**: Use context managers for image processing

### Throughput Optimization

1. **Workers**: Scale workers based on CPU cores
2. **Threads**: Use threads for I/O-bound operations
3. **Rate Limiting**: Protect against traffic spikes
4. **Load Balancing**: Distribute across multiple instances

## Monitoring

### Key Metrics to Track

- Request latency (P50, P95, P99)
- Memory usage (current, peak)
- Model inference time
- Error rate
- Request rate
- Cold start frequency (Lambda)

### Alerting Thresholds

| Metric | Warning | Critical |
|--------|---------|----------|
| P95 Latency | > 2000ms | > 5000ms |
| Memory Usage | > 80% | > 95% |
| Error Rate | > 1% | > 5% |
| Cold Start Rate | > 10% | > 25% |
