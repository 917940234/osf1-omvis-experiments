from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

from osf1_experiments.cohort import normalize_patient_id


IMAGE_FEATURE_COLUMNS = [
    "vessel_area_fraction",
    "skeleton_length_density",
    "connected_component_count",
    "largest_component_fraction",
    "mean_vessel_width",
    "vessel_width_p25",
    "vessel_width_p50",
    "vessel_width_p75",
    "branch_point_count",
    "end_point_count",
    "branch_point_density",
    "end_point_density",
    "orientation_entropy",
    "width_cv",
    "endpoint_branch_ratio",
    "loop_component_count",
    "loop_area_fraction",
    "segment_tortuosity_mean",
    "segment_tortuosity_p75",
]

V2_MEAN_FEATURE_OVERRIDES = {
    "width_cv": "width_cv",
    "endpoint_branch_ratio": "endpoint_branch_ratio",
    "loop_component_count": "loop_component_count",
    "loop_area_fraction": "loop_area_fraction",
    "segment_tortuosity_mean": "segment_tortuosity_mean",
    "segment_tortuosity_p75": "segment_tortuosity_p75",
}


def load_csv_rows(csv_path: Path) -> list[dict[str, str]]:
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        if "patient_id" in row:
            row["patient_id"] = normalize_patient_id(row["patient_id"])
    return rows


def _unique_non_empty(values: list[str]) -> list[str]:
    normalized = [str(value).strip() for value in values if str(value).strip()]
    return sorted(set(normalized))


def _summarize_text(values: list[str]) -> str:
    unique_values = _unique_non_empty(values)
    if not unique_values:
        return ""
    if len(unique_values) == 1:
        return unique_values[0]
    return " | ".join(unique_values)


def _summarize_magnification(values: list[str]) -> tuple[str, str]:
    unique_values = _unique_non_empty(values)
    if not unique_values:
        return "", ""
    if len(unique_values) == 1:
        return unique_values[0], unique_values[0]
    return "mixed", " | ".join(unique_values)


def get_patient_feature_field_names(feature_name: str) -> tuple[str, str | None]:
    mean_field = V2_MEAN_FEATURE_OVERRIDES.get(feature_name, f"{feature_name}_mean")
    max_field = None if feature_name in V2_MEAN_FEATURE_OVERRIDES else f"{mean_field}_max"
    return mean_field, max_field


def merge_image_features_with_cohort(
    cohort_rows: list[dict[str, str]],
    image_feature_rows: list[dict[str, str]],
) -> list[dict[str, str]]:
    features_by_image = {row["image_file"]: row for row in image_feature_rows}
    merged_rows: list[dict[str, str]] = []
    for cohort_row in cohort_rows:
        feature_row = features_by_image.get(cohort_row["image_file"])
        if feature_row is None:
            continue
        merged = dict(cohort_row)
        for key in IMAGE_FEATURE_COLUMNS:
            merged[key] = feature_row[key]
        merged_rows.append(merged)
    return merged_rows


def aggregate_patient_level(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    grouped_rows: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        patient_id = normalize_patient_id(row["patient_id"])
        normalized_row = dict(row)
        normalized_row["patient_id"] = patient_id
        grouped_rows[patient_id].append(normalized_row)

    aggregated_rows: list[dict[str, str]] = []
    for patient_id, patient_rows in grouped_rows.items():
        base = dict(patient_rows[0])
        magnification, magnification_detail = _summarize_magnification(
            [row["magnification"] for row in patient_rows]
        )
        aggregated = {
            "patient_id": patient_id,
            "diagnosis_group": base["diagnosis_group"],
            "diagnosis_uncertain": base["diagnosis_uncertain"],
            "age": base["age"],
            "gender": base["gender"],
            "location": base["location"],
            "magnification": magnification or base["magnification"],
            "magnification_detail": magnification_detail,
            "clinical_diagnosis": _summarize_text(
                [row["clinical_diagnosis"] for row in patient_rows]
            ),
            "microscopic_findings": _summarize_text(
                [row["microscopic_findings"] for row in patient_rows]
            ),
            "image_count": str(len(patient_rows)),
            "report_count": str(len({row["report_id"] for row in patient_rows})),
            "is_main_analysis": str(
                int(base["diagnosis_group"] in {"oral_leukoplakia_related", "osmf_related"})
            ),
            "is_sensitivity_certain_only": str(
                int(
                    base["diagnosis_group"] in {"oral_leukoplakia_related", "osmf_related"}
                    and str(base["diagnosis_uncertain"]) == "0"
                )
            ),
            "is_lip_mucosa": str(int(base["location"] == "唇黏膜")),
            "analysis_level": "patient",
            "cohort_version": "v2",
        }
        for feature_name in IMAGE_FEATURE_COLUMNS:
            values = [float(row[feature_name]) for row in patient_rows]
            mean_field, max_field = get_patient_feature_field_names(feature_name)
            aggregated[mean_field] = f"{sum(values) / len(values):.8f}"
            if max_field is not None:
                aggregated[max_field] = f"{max(values):.8f}"
        aggregated_rows.append(aggregated)
    return sorted(aggregated_rows, key=lambda row: row["patient_id"])


def aggregate_report_level(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    grouped_rows: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        normalized_row = dict(row)
        normalized_row["patient_id"] = normalize_patient_id(row["patient_id"])
        grouped_rows[row["report_id"]].append(normalized_row)

    aggregated_rows: list[dict[str, str]] = []
    for report_id, report_rows in grouped_rows.items():
        base = dict(report_rows[0])
        patient_ids = sorted({normalize_patient_id(row["patient_id"]) for row in report_rows})
        magnification, magnification_detail = _summarize_magnification(
            [row["magnification"] for row in report_rows]
        )
        aggregated = {
            "report_id": report_id,
            "patient_id": _summarize_text(patient_ids),
            "patient_count": str(len(patient_ids)),
            "diagnosis_group": _summarize_text([row["diagnosis_group"] for row in report_rows]),
            "diagnosis_uncertain": str(
                max(int(str(row["diagnosis_uncertain"])) for row in report_rows)
            ),
            "age": base["age"],
            "gender": base["gender"],
            "location": _summarize_text([row["location"] for row in report_rows]),
            "magnification": magnification,
            "magnification_detail": magnification_detail,
            "clinical_diagnosis": _summarize_text(
                [row["clinical_diagnosis"] for row in report_rows]
            ),
            "microscopic_findings": _summarize_text(
                [row["microscopic_findings"] for row in report_rows]
            ),
            "image_count": str(len(report_rows)),
            "is_main_analysis": str(
                int(base["diagnosis_group"] in {"oral_leukoplakia_related", "osmf_related"})
            ),
            "is_sensitivity_certain_only": str(
                int(
                    base["diagnosis_group"] in {"oral_leukoplakia_related", "osmf_related"}
                    and str(base["diagnosis_uncertain"]) == "0"
                )
            ),
            "is_lip_mucosa": str(
                int(_summarize_text([row["location"] for row in report_rows]) == "唇黏膜")
            ),
            "analysis_level": "report",
            "cohort_version": "v2",
        }
        for feature_name in IMAGE_FEATURE_COLUMNS:
            values = [float(row[feature_name]) for row in report_rows]
            mean_field, max_field = get_patient_feature_field_names(feature_name)
            aggregated[mean_field] = f"{sum(values) / len(values):.8f}"
            if max_field is not None:
                aggregated[max_field] = f"{max(values):.8f}"
        aggregated_rows.append(aggregated)
    return sorted(aggregated_rows, key=lambda row: row["report_id"])


def write_csv(rows: list[dict[str, str]], output_csv: Path) -> None:
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise ValueError(f"No rows available for writing: {output_csv}")
    fieldnames: list[str] = []
    for row in rows:
        for key in row.keys():
            if key not in fieldnames:
                fieldnames.append(key)
    with output_csv.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def merge_analysis_table_with_terms(
    analysis_rows: list[dict[str, str]],
    term_rows: list[dict[str, str]],
    key_field: str,
) -> list[dict[str, str]]:
    if not term_rows:
        return [dict(row) for row in analysis_rows]
    terms_by_key = {str(row[key_field]): row for row in term_rows}
    term_fieldnames = [
        key
        for key in term_rows[0].keys()
        if key
        not in {
            key_field,
            "diagnosis_group",
            "diagnosis_uncertain",
            "clinical_diagnosis",
            "microscopic_findings",
        }
    ]
    merged_rows: list[dict[str, str]] = []
    for analysis_row in analysis_rows:
        merged = dict(analysis_row)
        term_row = terms_by_key.get(str(analysis_row[key_field]))
        if term_row is not None:
            for key, value in term_row.items():
                if key in {
                    key_field,
                    "diagnosis_group",
                    "diagnosis_uncertain",
                    "clinical_diagnosis",
                    "microscopic_findings",
                }:
                    continue
                merged[key] = value
        else:
            for key in term_fieldnames:
                merged[key] = "0"
        merged_rows.append(merged)
    return merged_rows


def merge_patient_table_with_terms(
    patient_rows: list[dict[str, str]],
    term_rows: list[dict[str, str]],
) -> list[dict[str, str]]:
    return merge_analysis_table_with_terms(
        analysis_rows=patient_rows,
        term_rows=term_rows,
        key_field="patient_id",
    )
