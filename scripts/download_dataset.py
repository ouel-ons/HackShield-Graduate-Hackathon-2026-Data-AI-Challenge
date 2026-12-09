"""Download the external vehicle damage dataset."""

from pathlib import Path

import kagglehub

DATASET = "hendrichscullen/vehide-dataset-automatic-vehicle-damage-detection"


def main() -> None:
    path = Path(kagglehub.dataset_download(DATASET))

    print(f"Dataset location: {path}")

    print("\nDataset contents:")

    for item in sorted(path.iterdir()):
        print(item.name)


if __name__ == "__main__":
    main()
