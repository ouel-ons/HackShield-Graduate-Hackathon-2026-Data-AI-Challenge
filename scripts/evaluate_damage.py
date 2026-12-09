"""Evaluate the trained damage detector on reserved test images."""

import argparse
import json
from pathlib import Path
from time import perf_counter

from ultralytics import YOLO


def main() -> None:
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--weights",
        type=Path,
        default=Path("runs/detect/runs/damage/vehide-pilot/weights/best.pt"),
    )

    parser.add_argument(
        "--data",
        type=Path,
        default=Path("data/external/vehide-yolo/dataset.yaml"),
    )

    args = parser.parse_args()

    if not args.weights.is_file():
        raise SystemExit("Trained weights not found")

    model = YOLO(str(args.weights))

    started = perf_counter()

    metrics = model.val(
        data=str(args.data.resolve()),
        split="test",
        device="cpu",
        imgsz=320,
        batch=4,
        workers=0,
        plots=True,
        project="runs/damage",
        name="heldout-test",
    )

    elapsed = perf_counter() - started

    report = {
        "split": "test",
        "weights": str(args.weights),
        "precision": float(metrics.box.mp),
        "recall": float(metrics.box.mr),
        "mAP50": float(metrics.box.map50),
        "mAP50_95": float(metrics.box.map),
        "speed_ms": {key: float(value) for key, value in metrics.speed.items()},
        "evaluation_seconds": elapsed,
        "per_class_mAP50_95": {
            model.names[index]: float(value)
            for index, value in enumerate(metrics.box.maps)
        },
    }

    output = Path("results/vision-evaluation.json")

    output.parent.mkdir(exist_ok=True)

    output.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
