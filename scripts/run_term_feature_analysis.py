from __future__ import annotations

import argparse
from pathlib import Path

from osf1_experiments.paths import resolve_project_paths
from osf1_experiments.statistics import get_subset_names, infer_analysis_level, load_patient_table
from osf1_experiments.term_analysis import (
    render_term_feature_heatmap,
    run_term_feature_associations,
    write_term_feature_associations_csv,
    write_term_feature_mapping_csv,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run clinical term to image-feature association analysis."
    )
    parser.add_argument(
        "--analysis-table",
        type=Path,
        default=None,
        help="Optional custom analysis-table path.",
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
        help="Which subset to analyze.",
    )
    parser.add_argument(
        "--min-positive",
        type=int,
        default=5,
        help="Minimum positive count required for inferential testing.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    paths = resolve_project_paths()
    default_table = (
        paths.outputs_root / "clinical_terms" / f"{args.analysis_level}_level_analysis_with_terms_v2.csv"
    )
    analysis_table = (
        args.analysis_table.resolve() if args.analysis_table is not None else default_table
    )
    analysis_df = load_patient_table(analysis_table)
    effective_level = infer_analysis_level(analysis_df)
    analysis_root = paths.outputs_root / "analysis_output"

    write_term_feature_mapping_csv(analysis_root / "term_feature_mapping.csv")

    for subset_name in get_subset_names(args.subset):
        results = run_term_feature_associations(
            patient_df=analysis_df,
            subset_name=subset_name,
            min_positive=args.min_positive,
        )
        output_csv = (
            analysis_root / f"term_feature_associations_{effective_level}_{subset_name}_v2.csv"
        )
        write_term_feature_associations_csv(results, output_csv)
        if subset_name in {"main", "lip_mucosa_certain_only"}:
            render_term_feature_heatmap(
                results,
                analysis_root
                / "figures"
                / f"term_feature_heatmap_{effective_level}_{subset_name}_v2.png",
                subset_name=subset_name,
                analysis_level=effective_level,
            )
        print(f"Wrote term-feature analysis to: {output_csv}")


if __name__ == "__main__":
    main()
