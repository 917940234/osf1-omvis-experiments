from __future__ import annotations

import argparse
from pathlib import Path

from osf1_experiments.cohort import (
    build_cohort_rows,
    build_patient_id_audit_rows,
    load_csv_rows,
    write_cohort_csv,
    write_patient_id_audit_csv,
)
from osf1_experiments.paths import resolve_project_paths


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build the image-level cohort table for OMVIS experiments."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional custom output CSV path.",
    )
    parser.add_argument(
        "--audit-output",
        type=Path,
        default=None,
        help="Optional patient-id audit CSV path.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    paths = resolve_project_paths()
    image_rows = load_csv_rows(paths.metadata_dir / "images.csv")
    cohort_rows = build_cohort_rows(image_rows)
    output_path = (
        args.output.resolve()
        if args.output is not None
        else (paths.outputs_root / "cohort" / "image_level_cohort_v2.csv")
    )
    audit_output = (
        args.audit_output.resolve()
        if args.audit_output is not None
        else (paths.outputs_root / "cohort" / "patient_id_audit_v2.csv")
    )
    audit_rows = build_patient_id_audit_rows(cohort_rows)
    write_cohort_csv(cohort_rows, output_path)
    write_patient_id_audit_csv(audit_rows, audit_output)
    print(f"Wrote cohort CSV to: {output_path}")
    print(f"Wrote patient-id audit CSV to: {audit_output}")
    print(f"Number of image rows: {len(cohort_rows)}")
    print(f"Number of flagged patient-id rows: {len(audit_rows)}")


if __name__ == "__main__":
    main()
