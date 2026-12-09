"""Fine-tune YOLO for vehicle damage detection."""

import argparse
import json
from pathlib import Path
from time import perf_counter

import torch
from ultralytics import YOLO


def main() -> None:
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--data",
        type=Path,
        default=Path("data/external/vehide-yolo/dataset.yaml"),
    )

    parser.add_argument(
        "--model",
        default="yolo11n.pt",
    )

    parser.add_argument(
        "--epochs",
        type=int,
        default=3,
    )

    parser.add_argument(
        "--imgsz",
        type=int,
        default=320,
    )

    parser.add_argument(
        "--batch",
        type=int,
        default=4,
    )

    parser.add_argument(
        "--threads",
        type=int,
        default=4,
    )

    parser.add_argument(
        "--name",
        default="vehide-pilot",
    )

    args = parser.parse_args()

    if not args.data.is_file():
        raise SystemExit("Dataset configuration not found")

    torch.set_num_threads(args.threads)

    print("Training device: CPU")
    print("CPU threads:", torch.get_num_threads())

    started = perf_counter()

    model = YOLO(args.model)

    results = model.train(
        data=str(args.data.resolve()),
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        device="cpu",
        workers=0,
        project=str(Path("runs/damage").resolve()),
        name=args.name,
        pretrained=True,
        optimizer="AdamW",
        seed=42,
        deterministic=True,
        patience=5,
        cache=False,
        amp=False,
        plots=True,
        save=True,
        verbose=True,
    )

    elapsed = perf_counter() - started

    output = Path(model.trainer.save_dir)

    report = {
        "base_model": args.model,
        "device": "cpu",
        "epochs": args.epochs,
        "image_size": args.imgsz,
        "batch_size": args.batch,
        "training_seconds": elapsed,
        "training_minutes": elapsed / 60,
        "best_weights": str(output / "weights" / "best.pt"),
        "validation_metrics": {
            key: float(value) for key, value in results.results_dict.items()
        },
    }

    results_dir = Path("results")

    results_dir.mkdir(exist_ok=True)

    (results_dir / "vision-training.json").write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print("\nTraining complete.")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
