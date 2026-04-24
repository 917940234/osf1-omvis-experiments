from __future__ import annotations

import argparse
from pathlib import Path

from osf1_experiments.features import extract_features_from_directory, write_image_features_csv
from osf1_experiments.paths import resolve_project_paths


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Extract vessel morphology features from traditional segmentation masks."
    )
    parser.add_argument(
        "--masks-dir",
        type=Path,
        default=None,
        help="Optional custom mask directory.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional output CSV path.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    paths = resolve_project_paths()
    masks_dir = (
        args.masks_dir.resolve()
        if args.masks_dir is not None
        else (paths.outputs_root / "segmentations" / "traditional_masks")
    )
    output_csv = (
        args.output.resolve()
        if args.output is not None
        else (paths.outputs_root / "features" / "image_level_features_v2.csv")
    )
    feature_rows = extract_features_from_directory(masks_dir)
    write_image_features_csv(feature_rows, output_csv)
    print(f"Wrote image features CSV to: {output_csv}")
    print(f"Number of image feature rows: {len(feature_rows)}")


if __name__ == "__main__":
    main()
