"""Convert VehiDE polygon annotations into YOLO detection labels."""

import argparse
import json
import math
import random
import shutil
from collections import Counter
from pathlib import Path

import yaml
from PIL import Image

CLASS_TRANSLATIONS = {
    "rach": "tear",
    "tray_son": "paint_scratch",
    "mat_bo_phan": "missing_part",
    "mop_lom": "dent",
}


def load_annotations(path: Path) -> dict:
    """Load VehiDE annotations."""

    return json.loads(path.read_text(encoding="utf-8"))


def discover_classes(*datasets: dict) -> list[str]:
    """Discover the dataset's complete class vocabulary."""

    return sorted(
        {
            region["class"]
            for dataset in datasets
            for annotation in dataset.values()
            for region in annotation.get("regions", [])
        }
    )


def index_images(root: Path) -> dict[str, Path]:
    """Index source images by filename."""

    images = {}

    for path in root.rglob("*"):
        if path.suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
            continue

        if path.name in images:
            raise ValueError(f"Duplicate image filename: {path.name}")

        images[path.name] = path

    return images


def polygon_to_bbox(
    xs: list,
    ys: list,
    width: int,
    height: int,
) -> tuple[float, float, float, float] | None:
    """Convert polygon coordinates into normalized YOLO coordinates."""

    if width <= 0 or height <= 0:
        return None

    if len(xs) != len(ys) or len(xs) < 3:
        return None

    if not all(math.isfinite(v) for v in xs + ys):
        return None

    xmin = max(0, min(width, min(xs)))
    xmax = max(0, min(width, max(xs)))

    ymin = max(0, min(height, min(ys)))
    ymax = max(0, min(height, max(ys)))

    box_width = xmax - xmin
    box_height = ymax - ymin

    if box_width <= 0 or box_height <= 0:
        return None

    return (
        (xmin + xmax) / (2 * width),
        (ymin + ymax) / (2 * height),
        box_width / width,
        box_height / height,
    )


def prepare_split(
    annotations: dict,
    images: dict[str, Path],
    class_ids: dict[str, int],
    output: Path,
    split: str,
    limit: int,
    seed: int,
) -> dict:
    """Prepare one dataset partition."""

    image_dir = output / "images" / split
    label_dir = output / "labels" / split

    image_dir.mkdir(parents=True, exist_ok=True)
    label_dir.mkdir(parents=True, exist_ok=True)

    filenames = sorted(annotations)

    rng = random.Random(seed)
    rng.shuffle(filenames)

    counts: Counter[str] = Counter()

    processed = 0
    missing = 0
    invalid_images = 0
    invalid_regions = 0
    empty_annotations = 0

    for filename in filenames:
        if limit > 0 and processed >= limit:
            break

        source = images.get(filename)

        if source is None:
            missing += 1
            continue

        try:
            with Image.open(source) as image:
                width, height = image.size
                image.verify()

        except (OSError, ValueError):
            invalid_images += 1
            continue

        annotation = annotations[filename]

        labels = []
        image_counts: Counter[str] = Counter()

        for region in annotation.get("regions", []):
            bbox = polygon_to_bbox(
                region["all_x"],
                region["all_y"],
                width,
                height,
            )

            if bbox is None:
                invalid_regions += 1
                continue

            class_name = region["class"]
            class_id = class_ids[class_name]

            coordinates = " ".join(f"{value:.8f}" for value in bbox)

            labels.append(f"{class_id} {coordinates}")

            image_counts[class_name] += 1

        if not labels:
            empty_annotations += 1
            continue

        destination = image_dir / source.name

        shutil.copy2(source, destination)

        label_path = label_dir / f"{source.stem}.txt"

        label_path.write_text(
            "\n".join(labels) + "\n",
            encoding="utf-8",
        )

        counts.update(image_counts)
        processed += 1

        if processed % 100 == 0:
            print(f"[{split}] {processed} images prepared")

    return {
        "split": split,
        "images": processed,
        "instances": sum(counts.values()),
        "class_distribution": dict(counts),
        "missing_images": missing,
        "invalid_images": invalid_images,
        "invalid_regions": invalid_regions,
        "empty_annotations": empty_annotations,
    }


def main() -> None:
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "dataset",
        type=Path,
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/external/vehide-yolo"),
    )

    parser.add_argument(
        "--train-limit",
        type=int,
        default=500,
    )

    parser.add_argument(
        "--val-limit",
        type=int,
        default=100,
    )

    parser.add_argument(
        "--test-limit",
        type=int,
        default=100,
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=42,
    )

    args = parser.parse_args()

    root = args.dataset.resolve()
    output = args.output.resolve()

    if output.exists() and any(output.iterdir()):
        raise SystemExit(
            "Output directory is not empty. Choose a new --output directory."
        )

    train_path = next(root.rglob("0Train_via_annos.json"))

    val_path = next(root.rglob("0Val_via_annos.json"))

    train = load_annotations(train_path)
    official_val = load_annotations(val_path)

    overlap = set(train) & set(official_val)

    if overlap:
        raise ValueError(f"Train/validation overlap: {len(overlap)}")

    classes = discover_classes(
        train,
        official_val,
    )

    class_ids = {name: index for index, name in enumerate(classes)}

    print("\nDiscovered classes:")

    for name, index in class_ids.items():
        print(f"  {index}: {name} -> {CLASS_TRANSLATIONS.get(name, name)}")

    # Reserve part of the official validation partition
    # for final testing.
    val_names = sorted(official_val)

    random.Random(args.seed).shuffle(val_names)

    midpoint = len(val_names) // 2

    validation = {name: official_val[name] for name in val_names[:midpoint]}

    test = {name: official_val[name] for name in val_names[midpoint:]}

    print("\nIndexing images...")

    images = index_images(root)

    print(f"Found {len(images)} images")

    statistics = []

    for split, annotations, limit in [
        ("train", train, args.train_limit),
        ("val", validation, args.val_limit),
        ("test", test, args.test_limit),
    ]:
        stats = prepare_split(
            annotations,
            images,
            class_ids,
            output,
            split,
            limit,
            args.seed,
        )

        statistics.append(stats)

    if any(item["images"] == 0 for item in statistics):
        raise RuntimeError("At least one dataset split is empty")

    configuration = {
        "path": str(output),
        "train": "images/train",
        "val": "images/val",
        "test": "images/test",
        "nc": len(classes),
        "names": {
            index: CLASS_TRANSLATIONS.get(name, name)
            for name, index in class_ids.items()
        },
    }

    yaml_path = output / "dataset.yaml"

    yaml_path.write_text(
        yaml.safe_dump(
            configuration,
            sort_keys=False,
        ),
        encoding="utf-8",
    )

    report = {
        "seed": args.seed,
        "original_classes": class_ids,
        "translated_classes": configuration["names"],
        "splits": statistics,
    }

    (output / "preparation.json").write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print("\nDataset preparation complete.")
    print(json.dumps(report, indent=2))
    print(f"\nYOLO configuration: {yaml_path}")


if __name__ == "__main__":
    main()
