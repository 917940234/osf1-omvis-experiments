from __future__ import annotations

import csv
import math
from dataclasses import dataclass
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

from osf1_experiments.statistics import (
    TARGET_GROUPS,
    benjamini_hochberg,
    compute_cliffs_delta,
    filter_analysis_subset,
    subset_display_name,
)


TERM_FEATURE_MAPPING = {
    "term_vascular_density_drop": [
        "vessel_area_fraction_mean",
        "skeleton_length_density_mean",
    ],
    "term_lumen_narrowing": [
        "mean_vessel_width_mean",
        "vessel_width_p25_mean",
        "vessel_width_p50_mean",
        "width_cv",
    ],
    "term_dot_like": [
        "mean_vessel_width_mean",
        "connected_component_count_mean",
        "endpoint_branch_ratio",
    ],
    "term_short_rod": [
        "mean_vessel_width_mean",
        "connected_component_count_mean",
        "endpoint_branch_ratio",
    ],
    "term_linear": [
        "branch_point_density_mean",
        "orientation_entropy_mean",
    ],
    "term_branching": [
        "branch_point_density_mean",
        "connected_component_count_mean",
        "largest_component_fraction_mean",
    ],
    "term_reticular": [
        "branch_point_density_mean",
        "connected_component_count_mean",
        "largest_component_fraction_mean",
    ],
    "term_ring_like": [
        "segment_tortuosity_mean",
        "segment_tortuosity_p75",
        "loop_component_count",
        "loop_area_fraction",
    ],
    "term_hairpin_like": [
        "segment_tortuosity_mean",
        "segment_tortuosity_p75",
        "loop_component_count",
        "loop_area_fraction",
    ],
    "term_wavy_like": [
        "segment_tortuosity_mean",
        "segment_tortuosity_p75",
        "loop_component_count",
        "loop_area_fraction",
    ],
    "term_atypical_vessel": [
        "width_cv",
        "segment_tortuosity_mean",
        "branch_point_density_mean",
        "orientation_entropy_mean",
    ],
}


@dataclass
class TermFeatureAssociationResult:
    term_name: str
    feature_name: str
    subset_name: str
    positive_n: int
    negative_n: int
    positive_mean: float
    positive_median: float
    negative_mean: float
    negative_median: float
    median_direction: str
    mannwhitney_u: float
    p_value: float
    q_value: float
    cliffs_delta: float
    inference_enabled: int


@dataclass
class TermGroupComparisonResult:
    term_name: str
    subset_name: str
    leukoplakia_positive_n: int
    leukoplakia_total_n: int
    leukoplakia_fraction: float
    osmf_positive_n: int
    osmf_total_n: int
    osmf_fraction: float
    odds_ratio: float
    p_value: float
    q_value: float
    fraction_difference: float
    enrichment_direction: str
    inference_enabled: int


def write_term_feature_mapping_csv(output_csv: Path) -> None:
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    rows = [
        {"term_name": term_name, "feature_name": feature_name}
        for term_name, feature_names in TERM_FEATURE_MAPPING.items()
        for feature_name in feature_names
    ]
    with output_csv.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["term_name", "feature_name"])
        writer.writeheader()
        writer.writerows(rows)


def run_term_feature_associations(
    patient_df: pd.DataFrame,
    subset_name: str,
    min_positive: int,
) -> list[TermFeatureAssociationResult]:
    subset_df = filter_analysis_subset(patient_df, subset_name=subset_name).copy()
    results: list[TermFeatureAssociationResult] = []
    inferable_indices: list[int] = []
    inferable_p_values: list[float] = []

    for term_name, feature_names in TERM_FEATURE_MAPPING.items():
        term_values = pd.to_numeric(subset_df[term_name], errors="coerce").fillna(0).astype(int)
        positive_mask = term_values == 1
        negative_mask = term_values == 0
        positive_n = int(positive_mask.sum())
        negative_n = int(negative_mask.sum())

        for feature_name in feature_names:
            feature_values = pd.to_numeric(subset_df[feature_name], errors="coerce")
            positive_values = feature_values[positive_mask].dropna().astype(float)
            negative_values = feature_values[negative_mask].dropna().astype(float)

            inference_enabled = int(
                positive_n >= min_positive and not positive_values.empty and not negative_values.empty
            )
            statistic = math.nan
            p_value = math.nan
            cliffs_delta = math.nan
            if inference_enabled:
                statistic, p_value = stats.mannwhitneyu(
                    positive_values,
                    negative_values,
                    alternative="two-sided",
                )
                cliffs_delta = compute_cliffs_delta(
                    positive_values.tolist(),
                    negative_values.tolist(),
                )

            median_delta = (
                float(positive_values.median() - negative_values.median())
                if not positive_values.empty and not negative_values.empty
                else math.nan
            )
            if math.isnan(median_delta):
                median_direction = "unavailable"
            elif median_delta > 0:
                median_direction = "positive_higher"
            elif median_delta < 0:
                median_direction = "positive_lower"
            else:
                median_direction = "equal"

            result = TermFeatureAssociationResult(
                term_name=term_name,
                feature_name=feature_name,
                subset_name=subset_name,
                positive_n=positive_n,
                negative_n=negative_n,
                positive_mean=float(positive_values.mean()) if not positive_values.empty else math.nan,
                positive_median=(
                    float(positive_values.median()) if not positive_values.empty else math.nan
                ),
                negative_mean=float(negative_values.mean()) if not negative_values.empty else math.nan,
                negative_median=(
                    float(negative_values.median()) if not negative_values.empty else math.nan
                ),
                median_direction=median_direction,
                mannwhitney_u=float(statistic),
                p_value=float(p_value),
                q_value=math.nan,
                cliffs_delta=float(cliffs_delta),
                inference_enabled=inference_enabled,
            )
            if inference_enabled:
                inferable_indices.append(len(results))
                inferable_p_values.append(result.p_value)
            results.append(result)

    q_values = benjamini_hochberg(inferable_p_values)
    for index, q_value in zip(inferable_indices, q_values):
        results[index].q_value = q_value
    return results


def write_term_feature_associations_csv(
    results: list[TermFeatureAssociationResult],
    output_csv: Path,
) -> None:
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with output_csv.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=list(TermFeatureAssociationResult.__dataclass_fields__.keys()),
        )
        writer.writeheader()
        for row in results:
            writer.writerow(row.__dict__)


def render_term_feature_heatmap(
    results: list[TermFeatureAssociationResult],
    output_path: Path,
    subset_name: str,
    analysis_level: str,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    terms = list(TERM_FEATURE_MAPPING.keys())
    features = sorted({feature for values in TERM_FEATURE_MAPPING.values() for feature in values})
    matrix = np.full((len(terms), len(features)), np.nan, dtype=float)

    for row in results:
        term_index = terms.index(row.term_name)
        feature_index = features.index(row.feature_name)
        matrix[term_index, feature_index] = row.cliffs_delta if row.inference_enabled else np.nan

    fig, axis = plt.subplots(figsize=(12, 7))
    image = axis.imshow(matrix, cmap="coolwarm", vmin=-1.0, vmax=1.0)
    axis.set_xticks(np.arange(len(features)))
    axis.set_xticklabels(features, rotation=45, ha="right")
    axis.set_yticks(np.arange(len(terms)))
    axis.set_yticklabels(terms)
    axis.set_title(
        f"{analysis_level.title()}-Level Term-Feature Heatmap ({subset_display_name(subset_name)})"
    )
    fig.colorbar(image, ax=axis, fraction=0.046, pad=0.04)
    fig.tight_layout()
    fig.savefig(output_path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def run_term_group_comparisons(
    analysis_df: pd.DataFrame,
    subset_name: str,
    min_positive: int,
) -> list[TermGroupComparisonResult]:
    subset_df = filter_analysis_subset(analysis_df, subset_name=subset_name).copy()
    term_names = list(TERM_FEATURE_MAPPING.keys()) + [
        "term_globular",
        "term_white_background",
        "term_white_plaque",
    ]
    results: list[TermGroupComparisonResult] = []
    inferable_indices: list[int] = []
    inferable_p_values: list[float] = []

    for term_name in term_names:
        leukoplakia_values = (
            pd.to_numeric(
                subset_df[subset_df["diagnosis_group"] == TARGET_GROUPS[0]][term_name],
                errors="coerce",
            )
            .fillna(0)
            .astype(int)
        )
        osmf_values = (
            pd.to_numeric(
                subset_df[subset_df["diagnosis_group"] == TARGET_GROUPS[1]][term_name],
                errors="coerce",
            )
            .fillna(0)
            .astype(int)
        )
        leukoplakia_positive = int((leukoplakia_values == 1).sum())
        osmf_positive = int((osmf_values == 1).sum())
        leukoplakia_total = int(leukoplakia_values.shape[0])
        osmf_total = int(osmf_values.shape[0])
        positive_total = leukoplakia_positive + osmf_positive

        inference_enabled = int(
            leukoplakia_total > 0 and osmf_total > 0 and positive_total >= min_positive
        )
        odds_ratio = math.nan
        p_value = math.nan
        if inference_enabled:
            contingency = [
                [leukoplakia_positive, leukoplakia_total - leukoplakia_positive],
                [osmf_positive, osmf_total - osmf_positive],
            ]
            odds_ratio, p_value = stats.fisher_exact(contingency, alternative="two-sided")

        leukoplakia_fraction = (
            float(leukoplakia_positive / leukoplakia_total) if leukoplakia_total else math.nan
        )
        osmf_fraction = float(osmf_positive / osmf_total) if osmf_total else math.nan
        fraction_difference = leukoplakia_fraction - osmf_fraction
        if math.isnan(fraction_difference):
            enrichment_direction = "unavailable"
        elif fraction_difference > 0:
            enrichment_direction = "leukoplakia_enriched"
        elif fraction_difference < 0:
            enrichment_direction = "osmf_enriched"
        else:
            enrichment_direction = "equal"

        result = TermGroupComparisonResult(
            term_name=term_name,
            subset_name=subset_name,
            leukoplakia_positive_n=leukoplakia_positive,
            leukoplakia_total_n=leukoplakia_total,
            leukoplakia_fraction=leukoplakia_fraction,
            osmf_positive_n=osmf_positive,
            osmf_total_n=osmf_total,
            osmf_fraction=osmf_fraction,
            odds_ratio=float(odds_ratio),
            p_value=float(p_value),
            q_value=math.nan,
            fraction_difference=fraction_difference,
            enrichment_direction=enrichment_direction,
            inference_enabled=inference_enabled,
        )
        if inference_enabled:
            inferable_indices.append(len(results))
            inferable_p_values.append(result.p_value)
        results.append(result)

    q_values = benjamini_hochberg(inferable_p_values)
    for index, q_value in zip(inferable_indices, q_values):
        results[index].q_value = q_value
    return results


def write_term_group_comparisons_csv(
    results: list[TermGroupComparisonResult],
    output_csv: Path,
) -> None:
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with output_csv.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=list(TermGroupComparisonResult.__dataclass_fields__.keys()),
        )
        writer.writeheader()
        for row in results:
            writer.writerow(row.__dict__)


def render_term_group_comparison_plot(
    results: list[TermGroupComparisonResult],
    output_path: Path,
    subset_name: str,
    analysis_level: str,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    plotted = [row for row in results if row.inference_enabled]
    if not plotted:
        return
    plotted = sorted(
        plotted,
        key=lambda row: (math.isfinite(row.q_value), -(row.q_value if math.isfinite(row.q_value) else 1.0)),
        reverse=True,
    )
    plotted = sorted(
        plotted,
        key=lambda row: (
            row.q_value if math.isfinite(row.q_value) else 1.0,
            -abs(row.fraction_difference),
        ),
    )[:10]

    y_positions = np.arange(len(plotted))
    leukoplakia_values = [row.leukoplakia_fraction for row in plotted]
    osmf_values = [row.osmf_fraction for row in plotted]
    labels = [row.term_name for row in plotted]

    fig, axis = plt.subplots(figsize=(10, 6))
    for y_position, left, right in zip(y_positions, leukoplakia_values, osmf_values):
        axis.plot([left, right], [y_position, y_position], color="#B0B7BF", linewidth=2.0)
    axis.scatter(leukoplakia_values, y_positions, color="#2F6690", label="Leukoplakia", s=50)
    axis.scatter(osmf_values, y_positions, color="#A23E48", label="OSMF", s=50)
    axis.set_yticks(y_positions)
    axis.set_yticklabels(labels)
    axis.invert_yaxis()
    axis.set_xlabel("Positive Fraction")
    axis.set_title(
        f"{analysis_level.title()}-Level Term Differences ({subset_display_name(subset_name)})"
    )
    axis.grid(axis="x", alpha=0.25)
    axis.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(output_path, dpi=200, bbox_inches="tight")
    plt.close(fig)
