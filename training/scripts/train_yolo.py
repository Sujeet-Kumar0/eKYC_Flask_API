#!/usr/bin/env python3
"""YOLO model training script for KYC document detection.

This script provides a standardized way to train YOLO models for
document detection tasks (Aadhaar, PAN, etc.).

Usage:
    python train_yolo.py --model aadhaar_front --epochs 100
    python train_yolo.py --model pan --epochs 50 --batch-size 16
"""

from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

# Model configurations
MODEL_CONFIGS = {
    "aadhaar_front": {
        "data_yaml": "datasets/aadhaar/front/data.yaml",
        "base_model": "yolov8n.pt",
        "imgsz": 640,
        "classes": ["name", "dob", "gender", "aadhaar_number", "photo", "vid"],
    },
    "aadhaar_back": {
        "data_yaml": "datasets/aadhaar/back/data.yaml",
        "base_model": "yolov8n.pt",
        "imgsz": 640,
        "classes": ["address", "pincode", "qr_code"],
    },
    "pan": {
        "data_yaml": "datasets/pan/data.yaml",
        "base_model": "yolov8n.pt",
        "imgsz": 640,
        "classes": ["name", "father_name", "dob", "pan_number", "photo"],
    },
    "classification": {
        "data_yaml": "datasets/classification/data.yaml",
        "base_model": "yolov8n-cls.pt",
        "imgsz": 224,
        "classes": ["aadhaar_front", "aadhaar_back", "pan", "other"],
    },
    "segmentation": {
        "data_yaml": "datasets/segmentation/data.yaml",
        "base_model": "yolov8n-seg.pt",
        "imgsz": 640,
        "classes": ["document"],
    },
}


def train_model(
    model_name: str,
    epochs: int = 100,
    batch_size: int = 16,
    device: str = "0",
    resume: bool = False,
) -> Path:
    """Train a YOLO model.

    Args:
        model_name: Name of the model to train (from MODEL_CONFIGS)
        epochs: Number of training epochs
        batch_size: Training batch size
        device: CUDA device (0, 1, etc.) or 'cpu'
        resume: Whether to resume from last checkpoint

    Returns:
        Path to the best model weights
    """
    from ultralytics import YOLO

    if model_name not in MODEL_CONFIGS:
        raise ValueError(f"Unknown model: {model_name}. Available: {list(MODEL_CONFIGS.keys())}")

    config = MODEL_CONFIGS[model_name]

    # Create output directory with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = Path(f"runs/{model_name}/{timestamp}")

    print(f"Training {model_name} model")
    print(f"Config: {config}")
    print(f"Output: {output_dir}")

    # Load base model
    model = YOLO(config["base_model"])

    # Train
    results = model.train(
        data=config["data_yaml"],
        epochs=epochs,
        batch=batch_size,
        imgsz=config["imgsz"],
        device=device,
        project=str(output_dir.parent),
        name=output_dir.name,
        resume=resume,
        patience=20,
        save=True,
        plots=True,
        verbose=True,
    )

    # Return path to best weights
    best_weights = output_dir / "weights" / "best.pt"
    print(f"Training complete. Best weights: {best_weights}")

    return best_weights


def main() -> None:
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Train YOLO models for KYC document detection")
    parser.add_argument(
        "--model",
        type=str,
        required=True,
        choices=list(MODEL_CONFIGS.keys()),
        help="Model to train",
    )
    parser.add_argument(
        "--epochs",
        type=int,
        default=100,
        help="Number of training epochs",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=16,
        help="Training batch size",
    )
    parser.add_argument(
        "--device",
        type=str,
        default="0",
        help="CUDA device (0, 1, etc.) or 'cpu'",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Resume from last checkpoint",
    )

    args = parser.parse_args()

    train_model(
        model_name=args.model,
        epochs=args.epochs,
        batch_size=args.batch_size,
        device=args.device,
        resume=args.resume,
    )


if __name__ == "__main__":
    main()
