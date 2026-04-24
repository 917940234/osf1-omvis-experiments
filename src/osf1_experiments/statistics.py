from __future__ import annotations

import csv
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats


TARGET_GROUPS = ("oral_leukoplakia_related", "osmf_related")
SUBSET_DEFINITIONS = {
    "main": {"certain_only": False, "location": None},
    "certain_only": {"certain_only": True, "location": None},
    "lip_mucosa_main": {"certain_only": False, "location": "唇黏膜"},
    "lip_mucosa_certain_only": {"certain_only": True, "location": "唇黏膜"},
}
PRIMARY_FEATURES = [
    "vessel_area_fraction_mean",
    "skeleton_length_density_mean",
    "connected_component_count_mean",
    "largest_component_fraction_mean",
    "mean_vessel_width_mean",
    "branch_point_density_mean",
    "end_point_density_mean",
    "orientation_entropy_mean",
    "width_cv",
    "endpoint_branch_ratio",
    "loop_component_count",
    "loop_area_fraction",
    "segment_tortuosity_mean",
    "segment_tortuosity_p75",
]
BOXPLOT_FEATURES = [
    ("endpoint_branch_ratio", "Endpoint / Branch Ratio"),
    ("branch_point_density_mean", "Branch Point Density"),
    ("width_cv", "Width CV"),
    ("vessel_area_fraction_mean", "Vessel Area Fraction"),
]


@dataclass
class ComparisonResult:
    feature_name: str
    subset_name: str
    n_leukoplakia: int
    n_osmf: int
    leukoplakia_mean: float
    leukoplakia_std: float
    leukoplakia_median: float
    osmf_mean: float
    osmf_std: float
    osmf_median: float
    mean_difference: float
    median_difference: float
    mannwhitney_u: float
    p_value: float
    q_value: float
    cliffs_delta: float


def load_patient_table(csv_path: Path) -> pd.DataFrame:
    dtype_map = {
        "patient_id": str,
        "report_id": str,
        "diagnosis_uncertain": str,
    }
    return pd.read_csv(csv_path, dtype=dtype_map, keep_default_na=False)


def get_subset_names(subset_name: str) -> list[str]:
    if subset_name == "all":
        return list(SUBSET_DEFINITIONS.keys())
    if subset_name not in SUBSET_DEFINITIONS:
        raise KeyError(f"Unknown subset: {subset_name}")
    return [subset_name]


def subset_display_name(subset_name: str) -> str:
    return subset_name.replace("_", " ").title()


def infer_analysis_level(df: pd.DataFrame) -> str:
    if "analysis_level" in df.columns and df["analysis_level"].nunique() == 1:
        return str(df["analysis_level"].iloc[0])
    if "report_id" in df.columns:
        return "report"
    return "patient"


def filter_analysis_subset(df: pd.DataFrame, subset_name: str) -> pd.DataFrame:
    if subset_name not in SUBSET_DEFINITIONS:
        raise KeyError(f"Unknown subset: {subset_name}")
    subset_spec = SUBSET_DEFINITIONS[subset_name]
    filtered = df[df["diagnosis_group"].isin(TARGET_GROUPS)].copy()
    if subset_spec["certain_only"]:
        filtered = filtered[filtered["diagnosis_uncertain"].astype(str) == "0"].copy()
    location_filter = subset_spec["location"]
    if location_filter is not None:
        filtered = filtered[filtered["location"].astype(str) == location_filter].copy()
    return filtered


def filter_target_groups(df: pd.DataFrame, certain_only: bool) -> pd.DataFrame:
    subset_name = "certain_only" if certain_only else "main"
    return filter_analysis_subset(df, subset_name)


def compute_cliffs_delta(group_a: Iterable[float], group_b: Iterable[float]) -> float:
    a_values = list(group_a)
    b_values = list(group_b)
    if not a_values or not b_values:
        return math.nan
    total = 0
    for a_value in a_values:
        for b_value in b_values:
            if a_value > b_value:
                total += 1
            elif a_value < b_value:
                total -= 1
    return total / (len(a_values) * len(b_values))


def benjamini_hochberg(p_values: list[float]) -> list[float]:
    if not p_values:
        return []
    indexed = sorted(enumerate(p_values), key=lambda item: item[1])
    q_values = [math.nan] * len(p_values)
    running_min = 1.0
    total = len(p_values)
    for rank, (index, p_value) in enumerate(reversed(indexed), start=1):
        adjusted = min(1.0, p_value * total / (total - rank + 1))
        running_min = min(running_min, adjusted)
        q_values[index] = running_min
    return q_values


def summarize_feature(df: pd.DataFrame, feature_name: str, subset_name: str) -> ComparisonResult:
    leukoplakia = (
        pd.to_numeric(
            df[df["diagnosis_group"] == "oral_leukoplakia_related"][feature_name],
            errors="coerce",
        )
        .dropna()
        .astype(float)
    )
    osmf = (
        pd.to_numeric(
            df[df["diagnosis_group"] == "osmf_related"][feature_name],
            errors="coerce",
        )
        .dropna()
        .astype(float)
    )

    statistic = math.nan
    p_value = math.nan
    if not leukoplakia.empty and not osmf.empty:
        statistic, p_value = stats.mannwhitneyu(leukoplakia, osmf, alternative="two-sided")

    return ComparisonResult(
        feature_name=feature_name,
        subset_name=subset_name,
        n_leukoplakia=int(leukoplakia.shape[0]),
        n_osmf=int(osmf.shape[0]),
        leukoplakia_mean=float(leukoplakia.mean()) if not leukoplakia.empty else math.nan,
        leukoplakia_std=float(leukoplakia.std(ddof=1)) if leukoplakia.shape[0] > 1 else 0.0,
        leukoplakia_median=float(leukoplakia.median()) if not leukoplakia.empty else math.nan,
        osmf_mean=float(osmf.mean()) if not osmf.empty else math.nan,
        osmf_std=float(osmf.std(ddof=1)) if osmf.shape[0] > 1 else 0.0,
        osmf_median=float(osmf.median()) if not osmf.empty else math.nan,
        mean_difference=(
            float(leukoplakia.mean() - osmf.mean())
            if not leukoplakia.empty and not osmf.empty
            else math.nan
        ),
        median_difference=(
            float(leukoplakia.median() - osmf.median())
            if not leukoplakia.empty and not osmf.empty
            else math.nan
        ),
        mannwhitney_u=float(statistic),
        p_value=float(p_value),
        q_value=math.nan,
        cliffs_delta=float(compute_cliffs_delta(leukoplakia.tolist(), osmf.tolist())),
    )


def run_group_comparisons(df: pd.DataFrame, subset_name: str) -> list[ComparisonResult]:
    results = [summarize_feature(df, feature_name, subset_name) for feature_name in PRIMARY_FEATURES]
    valid_indices = [index for index, row in enumerate(results) if math.isfinite(row.p_value)]
    q_values = benjamini_hochberg([results[index].p_value for index in valid_indices])
    for index, q_value in zip(valid_indices, q_values):
        results[index].q_value = q_value
    return results


def write_comparison_csv(results: list[ComparisonResult], output_csv: Path) -> None:
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with output_csv.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(ComparisonResult.__dataclass_fields__.keys()))
        writer.writeheader()
        for row in results:
            writer.writerow(row.__dict__)


def render_boxplot_figure(
    df: pd.DataFrame,
    output_path: Path,
    subset_name: str,
    analysis_level: str,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    for axis, (feature_name, title) in zip(axes.flat, BOXPLOT_FEATURES):
        data = [
            pd.to_numeric(
                df[df["diagnosis_group"] == "oral_leukoplakia_related"][feature_name],
                errors="coerce",
            ).dropna(),
            pd.to_numeric(
                df[df["diagnosis_group"] == "osmf_related"][feature_name],
                errors="coerce",
            ).dropna(),
        ]
        axis.boxplot(data, tick_labels=["Leukoplakia", "OSMF"])
        axis.set_title(title)
        axis.grid(alpha=0.25)
    fig.suptitle(
        f"{analysis_level.title()}-Level Feature Comparison ({subset_display_name(subset_name)})"
    )
    fig.tight_layout()
    fig.savefig(output_path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def render_effectsize_forestplot(
    results: list[ComparisonResult],
    output_path: Path,
    analysis_level: str,
    subset_name: str,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    ordered = sorted(results, key=lambda row: abs(row.cliffs_delta), reverse=True)
    y_positions = np.arange(len(ordered))
    effect_sizes = [row.cliffs_delta for row in ordered]
    labels = [row.feature_name for row in ordered]
    colors = ["#2F6690" if value >= 0 else "#A23E48" for value in effect_sizes]

    fig, axis = plt.subplots(figsize=(10, 6))
    axis.barh(y_positions, effect_sizes, color=colors, alpha=0.85)
    axis.axvline(0.0, color="black", linewidth=1.0)
    axis.set_yticks(y_positions)
    axis.set_yticklabels(labels)
    axis.invert_yaxis()
    axis.set_xlabel("Cliff's delta")
    axis.set_title(
        f"{analysis_level.title()}-Level Effect Sizes ({subset_display_name(subset_name)})"
    )
    axis.grid(axis="x", alpha=0.25)
    fig.tight_layout()
    fig.savefig(output_path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def build_cohort_balance_rows(df: pd.DataFrame, subset_name: str) -> list[dict[str, str]]:
    target_df = filter_analysis_subset(df, subset_name=subset_name)
    rows: list[dict[str, str]] = []

    for column_name in ("age", "image_count"):
        numeric = pd.to_numeric(target_df[column_name], errors="coerce")
        for group_name in TARGET_GROUPS:
            group_values = numeric[target_df["diagnosis_group"] == group_name].dropna()
            for statistic_name, statistic_value in (
                ("n", float(group_values.shape[0])),
                ("mean", float(group_values.mean()) if not group_values.empty else math.nan),
                ("std", float(group_values.std(ddof=1)) if group_values.shape[0] > 1 else 0.0),
                ("median", float(group_values.median()) if not group_values.empty else math.nan),
                ("min", float(group_values.min()) if not group_values.empty else math.nan),
                ("max", float(group_values.max()) if not group_values.empty else math.nan),
            ):
                rows.append(
                    {
                        "subset_name": subset_name,
                        "variable": column_name,
                        "summary_type": "numeric",
                        "level": statistic_name,
                        "group_name": group_name,
                        "value": (
                            f"{statistic_value:.8f}" if math.isfinite(statistic_value) else ""
                        ),
                    }
                )

    for column_name in ("gender", "location", "magnification"):
        group_counts = pd.crosstab(target_df["diagnosis_group"], target_df[column_name])
        if group_counts.empty:
            continue
        group_counts = group_counts.reindex(index=list(TARGET_GROUPS), fill_value=0)
        totals = group_counts.sum(axis=1).replace(0, np.nan)
        for level in group_counts.columns:
            rows.append(
                {
                    "subset_name": subset_name,
                    "variable": column_name,
                    "summary_type": "categorical",
                    "level": str(level),
                    "leukoplakia_n": str(int(group_counts.loc["oral_leukoplakia_related", level])),
                    "osmf_n": str(int(group_counts.loc["osmf_related", level])),
                    "leukoplakia_fraction": (
                        f"{float(group_counts.loc['oral_leukoplakia_related', level] / totals.loc['oral_leukoplakia_related']):.8f}"
                        if not math.isnan(float(totals.loc["oral_leukoplakia_related"]))
                        else ""
                    ),
                    "osmf_fraction": (
                        f"{float(group_counts.loc['osmf_related', level] / totals.loc['osmf_related']):.8f}"
                        if not math.isnan(float(totals.loc["osmf_related"]))
                        else ""
                    ),
                }
            )
    return rows


def write_balance_csv(rows: list[dict[str, str]], output_csv: Path) -> None:
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise ValueError(f"No rows available for writing: {output_csv}")
    fieldnames: list[str] = []
    for row in rows:
        for key in row:
            if key not in fieldnames:
                fieldnames.append(key)
    with output_csv.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
