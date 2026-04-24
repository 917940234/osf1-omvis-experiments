from __future__ import annotations

import argparse
from pathlib import Path

from osf1_experiments.analysis_tables import (
    aggregate_report_level,
    aggregate_patient_level,
    load_csv_rows,
    merge_image_features_with_cohort,
    write_csv,
)
from osf1_experiments.paths import resolve_project_paths


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build merged image-level and patient-level analysis tables."
    )
    parser.add_argument(
        "--cohort-csv",
        type=Path,
        default=None,
        help="Optional custom cohort CSV path.",
    )
    parser.add_argument(
        "--features-csv",
        type=Path,
        default=None,
        help="Optional custom image features CSV path.",
    )
    parser.add_argument(
        "--image-output",
        type=Path,
        default=None,
        help="Optional custom merged image-level output path.",
    )
    parser.add_argument(
        "--patient-output",
        type=Path,
        default=None,
        help="Optional custom patient-level output path.",
    )
    parser.add_argument(
        "--report-output",
        type=Path,
        default=None,
        help="Optional custom report-level output path.",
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

    cohort_rows = load_csv_rows(cohort_csv)
    feature_rows = load_csv_rows(features_csv)
    merged_rows = merge_image_features_with_cohort(cohort_rows, feature_rows)
    patient_rows = aggregate_patient_level(merged_rows)
    report_rows = aggregate_report_level(merged_rows)

    merged_output = (
        args.image_output.resolve()
        if args.image_output is not None
        else (paths.outputs_root / "analysis_tables" / "image_level_analysis_table_v2.csv")
    )
    patient_output = (
        args.patient_output.resolve()
        if args.patient_output is not None
        else (paths.outputs_root / "analysis_tables" / "patient_level_analysis_table_v2.csv")
    )
    report_output = (
        args.report_output.resolve()
        if args.report_output is not None
        else (paths.outputs_root / "analysis_tables" / "report_level_analysis_table_v2.csv")
    )

    write_csv(merged_rows, merged_output)
    write_csv(patient_rows, patient_output)
    write_csv(report_rows, report_output)

    print(f"Wrote image-level analysis table to: {merged_output}")
    print(f"Wrote patient-level analysis table to: {patient_output}")
    print(f"Wrote report-level analysis table to: {report_output}")
    print(f"Number of image-level merged rows: {len(merged_rows)}")
    print(f"Number of patient-level rows: {len(patient_rows)}")
    print(f"Number of report-level rows: {len(report_rows)}")


if __name__ == "__main__":
    main()
