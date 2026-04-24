from __future__ import annotations

import csv
from pathlib import Path

import pandas as pd

from osf1_experiments.cohort import normalize_patient_id


TERM_PATTERNS = {
    "term_vascular_density_drop": ["血管密度下降", "血管萎缩", "血管消失"],
    "term_lumen_narrowing": ["管腔变细", "管腔较细"],
    "term_dot_like": ["点状"],
    "term_globular": ["球状"],
    "term_linear": ["线状"],
    "term_short_rod": ["短棒状"],
    "term_ring_like": ["环状"],
    "term_hairpin_like": ["发夹状"],
    "term_wavy_like": ["波浪状", "波浪样"],
    "term_branching": ["分枝状"],
    "term_reticular": ["网状"],
    "term_atypical_vessel": ["不典型血管"],
    "term_white_background": ["白色背景", "白粉色背景"],
    "term_white_plaque": ["瓷白色斑片", "瓷白斑", "白斑"],
}

TERM_FIELDNAMES = list(TERM_PATTERNS.keys())
METADATA_FIELDNAMES = [
    "diagnosis_group",
    "diagnosis_uncertain",
    "clinical_diagnosis",
    "microscopic_findings",
]


def encode_terms(text: str) -> dict[str, int]:
    normalized = text or ""
    encoded: dict[str, int] = {}
    for field_name, patterns in TERM_PATTERNS.items():
        encoded[field_name] = int(any(pattern in normalized for pattern in patterns))
    return encoded


def infer_analysis_key_field(analysis_df: pd.DataFrame) -> str:
    if "report_id" in analysis_df.columns:
        return "report_id"
    if "patient_id" in analysis_df.columns:
        return "patient_id"
    raise KeyError("Expected either 'report_id' or 'patient_id' in the analysis table.")


def build_clinical_term_rows(
    analysis_df: pd.DataFrame,
    key_field: str | None = None,
) -> list[dict[str, str]]:
    effective_key_field = key_field or infer_analysis_key_field(analysis_df)
    rows: list[dict[str, str]] = []
    for row in analysis_df.to_dict(orient="records"):
        encoded = encode_terms(str(row["microscopic_findings"]))
        output_row: dict[str, str] = {
            effective_key_field: str(row[effective_key_field]),
            "diagnosis_group": str(row["diagnosis_group"]),
            "diagnosis_uncertain": str(row["diagnosis_uncertain"]),
            "clinical_diagnosis": str(row["clinical_diagnosis"]),
            "microscopic_findings": str(row["microscopic_findings"]),
        }
        if "patient_id" in row and effective_key_field != "patient_id":
            output_row["patient_id"] = normalize_patient_id(row["patient_id"])
        if "report_id" in row and effective_key_field != "report_id":
            output_row["report_id"] = str(row["report_id"])
        for field_name, value in encoded.items():
            output_row[field_name] = str(value)
        rows.append(output_row)
    return rows


def write_clinical_terms_csv(rows: list[dict[str, str]], output_csv: Path) -> None:
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise ValueError(f"No clinical term rows available for writing: {output_csv}")

    first_row = rows[0]
    key_field = "report_id" if "report_id" in first_row else "patient_id"
    fieldnames = [key_field]
    for optional_field in ("patient_id", "report_id"):
        if optional_field in first_row and optional_field != key_field:
            fieldnames.append(optional_field)
    fieldnames.extend(METADATA_FIELDNAMES)
    fieldnames.extend(TERM_FIELDNAMES)

    with output_csv.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
