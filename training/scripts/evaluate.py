#!/usr/bin/env python3
"""Model evaluation script for KYC document detection models.

This script evaluates trained YOLO models on validation datasets
and generates performance metrics.

Usage:
    python evaluate.py --model models/aadhaar_front/v1.0/best.pt
    python evaluate.py --model models/pan/v1.0/best.pt --data datasets/pan/data.yaml
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def evaluate_model(
    model_path: str,
    data_yaml: str | None = None,
    device: str = "0",
    output_dir: str | None = None,
) -> dict:
    """Evaluate a YOLO model.

    Args:
        model_path: Path to model weights
        data_yaml: Path to data.yaml (optional, uses model's default if not provided)
        device: CUDA device or 'cpu'
        output_dir: Directory to save evaluation results

    Returns:
        Dictionary containing evaluation metrics
    """
    from ultralytics import YOLO

    print(f"Evaluating model: {model_path}")

    # Load model
    model = YOLO(model_path)

    # Run validation
    val_kwargs = {
        "device": device,
        "verbose": True,
        "plots": True,
    }
    if data_yaml:
        val_kwargs["data"] = data_yaml

    results = model.val(**val_kwargs)

    # Extract metrics
    metrics = {
        "model_path": str(model_path),
        "mAP50": float(results.box.map50) if hasattr(results, "box") else None,
        "mAP50-95": float(results.box.map) if hasattr(results, "box") else None,
        "precision": float(results.box.mp) if hasattr(results, "box") else None,
        "recall": float(results.box.mr) if hasattr(results, "box") else None,
    }

    # Add per-class metrics if available
    if hasattr(results, "box") and hasattr(results.box, "ap_class_index"):
        class_metrics = {}
        for i, class_idx in enumerate(results.box.ap_class_index):
            class_name = results.names[class_idx]
            class_metrics[class_name] = {
                "ap50": float(results.box.ap50[i]),
                "ap": float(results.box.ap[i]),
            }
        metrics["per_class"] = class_metrics

    # Save results
    if output_dir:
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        results_file = output_path / "evaluation_results.json"
        with open(results_file, "w") as f:
            json.dump(metrics, f, indent=2)
        print(f"Results saved to: {results_file}")

    # Print summary
    print("\n" + "=" * 50)
    print("Evaluation Results")
    print("=" * 50)
    print(f"mAP@50:    {metrics['mAP50']:.4f}" if metrics["mAP50"] else "mAP@50: N/A")
    print(f"mAP@50-95: {metrics['mAP50-95']:.4f}" if metrics["mAP50-95"] else "mAP@50-95: N/A")
    print(f"Precision: {metrics['precision']:.4f}" if metrics["precision"] else "Precision: N/A")
    print(f"Recall:    {metrics['recall']:.4f}" if metrics["recall"] else "Recall: N/A")
    print("=" * 50)

    return metrics


def main() -> None:
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Evaluate YOLO models for KYC document detection")
    parser.add_argument(
        "--model",
        type=str,
        required=True,
        help="Path to model weights (.pt file)",
    )
    parser.add_argument(
        "--data",
        type=str,
        default=None,
        help="Path to data.yaml (optional)",
    )
    parser.add_argument(
        "--device",
        type=str,
        default="0",
        help="CUDA device (0, 1, etc.) or 'cpu'",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Directory to save evaluation results",
    )

    args = parser.parse_args()

    evaluate_model(
        model_path=args.model,
        data_yaml=args.data,
        device=args.device,
        output_dir=args.output,
    )


if __name__ == "__main__":
    main()
