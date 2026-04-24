from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from osf1_experiments.analysis_tables import (
    load_csv_rows,
    merge_analysis_table_with_terms,
    write_csv,
)
from osf1_experiments.clinical_terms import (
    build_clinical_term_rows,
    infer_analysis_key_field,
    write_clinical_terms_csv,
)
from osf1_experiments.paths import resolve_project_paths


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build structured clinical term tables from microscopic findings."
    )
    parser.add_argument(
        "--analysis-table",
        type=Path,
        default=None,
        help="Optional analysis table path.",
    )
    parser.add_argument(
        "--analysis-level",
        choices=("patient", "report", "auto"),
        default="auto",
        help="Analysis unit used for default paths and output names.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    paths = resolve_project_paths()
    if args.analysis_level == "report":
        default_table = paths.outputs_root / "analysis_tables" / "report_level_analysis_table_v2.csv"
    else:
        default_table = paths.outputs_root / "analysis_tables" / "patient_level_analysis_table_v2.csv"
    analysis_table = (
        args.analysis_table.resolve()
        if args.analysis_table is not None
        else default_table
    )
    analysis_df = pd.read_csv(analysis_table, dtype=str, keep_default_na=False)
    key_field = (
        infer_analysis_key_field(analysis_df)
        if args.analysis_level == "auto"
        else ("report_id" if args.analysis_level == "report" else "patient_id")
    )
    level_name = "report" if key_field == "report_id" else "patient"
    term_rows = build_clinical_term_rows(analysis_df, key_field=key_field)

    term_output = paths.outputs_root / "clinical_terms" / f"{level_name}_level_clinical_terms_v2.csv"
    write_clinical_terms_csv(term_rows, term_output)

    analysis_rows = load_csv_rows(analysis_table)
    merged_rows = merge_analysis_table_with_terms(
        analysis_rows=analysis_rows,
        term_rows=term_rows,
        key_field=key_field,
    )
    merged_output = (
        paths.outputs_root / "clinical_terms" / f"{level_name}_level_analysis_with_terms_v2.csv"
    )
    write_csv(merged_rows, merged_output)

    print(f"Wrote clinical term table to: {term_output}")
    print(f"Wrote merged patient+terms table to: {merged_output}")
    print(f"Number of rows: {len(merged_rows)}")


if __name__ == "__main__":
    main()
