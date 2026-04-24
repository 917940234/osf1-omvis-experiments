from __future__ import annotations

import argparse
from pathlib import Path

from osf1_experiments.paths import resolve_project_paths
from osf1_experiments.statistics import (
    build_cohort_balance_rows,
    filter_analysis_subset,
    get_subset_names,
    infer_analysis_level,
    load_patient_table,
    render_boxplot_figure,
    render_effectsize_forestplot,
    run_group_comparisons,
    write_balance_csv,
    write_comparison_csv,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run group statistics for oral leukoplakia vs OSMF vascular features."
    )
    parser.add_argument(
        "--analysis-table",
        type=Path,
        default=None,
        help="Optional analysis-table path.",
    )
    parser.add_argument(
        "--analysis-level",
        choices=("patient", "report"),
        default="patient",
        help="Analysis unit used for default input/output naming.",
    )
    parser.add_argument(
        "--subset",
        choices=("all", "main", "certain_only", "lip_mucosa_main", "lip_mucosa_certain_only"),
        default="all",
        help="Subset to analyze.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    paths = resolve_project_paths()
    default_table = (
        paths.outputs_root / "analysis_tables" / f"{args.analysis_level}_level_analysis_table_v2.csv"
    )
    analysis_table = (
        args.analysis_table.resolve() if args.analysis_table is not None else default_table
    )
    analysis_df = load_patient_table(analysis_table)
    effective_level = infer_analysis_level(analysis_df)

    analysis_root = paths.outputs_root / "analysis_output"
    subset_names = get_subset_names(args.subset)

    for subset_name in subset_names:
        subset_df = filter_analysis_subset(analysis_df, subset_name=subset_name)
        results = run_group_comparisons(subset_df, subset_name=subset_name)
        write_comparison_csv(
            results,
            analysis_root / f"group_stats_{effective_level}_{subset_name}_v2.csv",
        )
        balance_rows = build_cohort_balance_rows(analysis_df, subset_name=subset_name)
        write_balance_csv(
            balance_rows,
            analysis_root / f"cohort_balance_{effective_level}_{subset_name}_v2.csv",
        )

        if subset_name in {"main", "lip_mucosa_certain_only"}:
            render_boxplot_figure(
                subset_df,
                analysis_root
                / "figures"
                / f"patient_group_comparison_{effective_level}_{subset_name}_v2.png",
                subset_name=subset_name,
                analysis_level=effective_level,
            )
            render_effectsize_forestplot(
                results,
                analysis_root
                / "figures"
                / f"feature_effectsize_forestplot_{effective_level}_{subset_name}_v2.png",
                analysis_level=effective_level,
                subset_name=subset_name,
            )

        print(
            f"Saved {effective_level}-level group statistics for {subset_name}: {len(subset_df)} rows"
        )


if __name__ == "__main__":
    main()
