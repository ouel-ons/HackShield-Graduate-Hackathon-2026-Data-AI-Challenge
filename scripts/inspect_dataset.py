"""Inspect vehicle damage dataset annotations."""

import argparse
import json
from pathlib import Path


def inspect_json(path: Path) -> None:
    print(f"\n{'=' * 60}")
    print(f"File: {path.name}")
    print("=" * 60)

    with path.open(encoding="utf-8") as file:
        data = json.load(file)

    print("Root type:", type(data).__name__)
    print("Root length:", len(data))

    if isinstance(data, dict):
        print("First keys:", list(data)[:10])

        if "_via_img_metadata" in data:
            data = data["_via_img_metadata"]

        if data:
            first_key = next(iter(data))

            print("\nFirst annotation:")
            print(
                json.dumps(
                    data[first_key],
                    indent=2,
                    ensure_ascii=False,
                )[:5000]
            )

    elif isinstance(data, list) and data:
        print("\nFirst annotation:")
        print(
            json.dumps(
                data[0],
                indent=2,
                ensure_ascii=False,
            )[:5000]
        )


def main() -> None:
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "dataset",
        type=Path,
    )

    args = parser.parse_args()

    root = args.dataset

    if not root.is_dir():
        raise SystemExit("Invalid dataset directory")

    files = list(root.rglob("*.json"))

    print(f"Found {len(files)} JSON files")

    for path in files:
        inspect_json(path)


if __name__ == "__main__":
    main()
