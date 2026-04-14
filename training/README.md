# KYC-API Training Code

This directory contains ML model training code, datasets, and trained model artifacts.

## Directory Structure

```
training/
├── datasets/           # Training datasets (not committed to git)
│   ├── aadhaar/       # Aadhaar card images
│   ├── pan/           # PAN card images
│   └── faces/         # Face matching datasets
├── models/            # Trained model weights
│   ├── aadhaar_front/ # Aadhaar front detection models
│   ├── aadhaar_back/  # Aadhaar back detection models
│   ├── pan/           # PAN detection models
│   ├── classification/# Document classification models
│   └── segmentation/  # Document segmentation models
└── scripts/           # Training scripts
    ├── train_yolo.py  # YOLO training script
    └── evaluate.py    # Model evaluation script
```

## Model Versioning

Models follow semantic versioning: `{model_name}/v{major}.{minor}/`

Example:
- `models/aadhaar_front/v1.0/best.pt`
- `models/aadhaar_front/v1.1/best.pt`

## Training Workflow

1. Prepare dataset in `datasets/` directory
2. Configure training parameters in script
3. Run training script
4. Evaluate model performance
5. Copy best weights to versioned directory

## Environment Setup

```bash
# Install training dependencies
poetry install --with training

# Or use pip
pip install ultralytics torch torchvision
```

## Training Commands

```bash
# Train Aadhaar front detection model
python scripts/train_yolo.py --model aadhaar_front --epochs 100

# Evaluate model
python scripts/evaluate.py --model models/aadhaar_front/v1.0/best.pt
```

## Notes

- Large dataset files are not committed to git (see .gitignore)
- Model weights are stored in cloud storage and downloaded at deployment
- Training should be done on GPU-enabled machines
