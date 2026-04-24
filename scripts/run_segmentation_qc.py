from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from osf1_experiments.paths import resolve_project_paths
from osf1_experiments.segmentation_qc import (
    build_qc_summary_rows,
    build_segmentation_qc_rows,
    render_segmentation_examples,
    write_example_rows,
    write_qc_rows,
    write_summary_rows,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run lightweight quality-control checks for traditional vessel segmentation."
    )
    parser.add_argument(
        "--cohort-csv",
        type=Path,
        default=None,
        help="Optional image-level cohort table path.",
    )
    parser.add_argument(
        "--features-csv",
        type=Path,
        default=None,
        help="Optional image-level feature table path.",
    )
    parser.add_argument(
        "--masks-dir",
        type=Path,
        default=None,
        help="Optional segmentation-mask directory.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    paths = resolve_project_paths()
    cohort_csv = (
        args.cohort_csv.resolve()
        if args.cohort_csv is not None
        else (paths.outputs_root / "cohort" / "image_level_cohort_v2.csv")
    )
    features_csv = (
        args.features_csv.resolve()
        if args.features_csv is not None
        else (paths.outputs_root / "features" / "image_level_features_v2.csv")
    )
    masks_dir = (
        args.masks_dir.resolve()
        if args.masks_dir is not None
        else (paths.outputs_root / "segmentations" / "traditional_masks")
    )

    cohort_df = pd.read_csv(cohort_csv, dtype=str, keep_default_na=False)
    feature_df = pd.read_csv(features_csv, dtype=str, keep_default_na=False)
    qc_rows, thresholds = build_segmentation_qc_rows(feature_df, cohort_df)
    summary_rows = build_qc_summary_rows(qc_rows, thresholds)

    qc_root = paths.outputs_root / "segmentation_qc"
    write_qc_rows(qc_rows, qc_root / "segmentation_qc_rows_v2.csv")
    write_summary_rows(summary_rows, qc_root / "segmentation_qc_summary_v2.csv")
    example_rows = render_segmentation_examples(
        qc_rows=qc_rows,
        images_dir=paths.images_dir,
        masks_dir=masks_dir,
        output_path=qc_root / "figures" / "segmentation_examples_v2.png",
    )
    write_example_rows(example_rows, qc_root / "segmentation_examples_v2.csv")

    print(f"Saved segmentation QC rows to: {qc_root / 'segmentation_qc_rows_v2.csv'}")
    print(f"Saved segmentation QC summary to: {qc_root / 'segmentation_qc_summary_v2.csv'}")
    print(f"Saved segmentation example figure to: {qc_root / 'figures' / 'segmentation_examples_v2.png'}")


if __name__ == "__main__":
    main()
