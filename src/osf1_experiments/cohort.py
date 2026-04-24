from __future__ import annotations

import csv
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


DIAGNOSIS_OSMF_PATTERN = re.compile(r"黏膜下?纤维化|下纤维化")


@dataclass(frozen=True)
class CohortRow:
    image_file: str
    report_id: str
    patient_id: str
    diagnosis_group: str
    diagnosis_uncertain: int
    age: str
    gender: str
    location: str
    magnification: str
    clinical_diagnosis: str
    microscopic_findings: str


@dataclass(frozen=True)
class PatientIdAuditRow:
    patient_id: str
    raw_patient_ids: str
    raw_patient_id_count: int
    diagnosis_groups: str
    diagnosis_group_count: int
    report_ids: str
    report_count: int
    image_count: int
    has_raw_id_collision: int
    has_mixed_diagnosis_group: int


def normalize_patient_id(raw_value: object) -> str:
    text = str(raw_value or "").strip()
    if text.endswith(".0") and text[:-2].isdigit():
        return text[:-2]
    return text


def normalize_diagnosis(raw_text: str) -> tuple[str, int]:
    text = (raw_text or "").replace("粘", "黏").strip()
    uncertain = 1 if "?" in text or "？" in text else 0
    if "白斑" in text:
        return "oral_leukoplakia_related", uncertain
    if DIAGNOSIS_OSMF_PATTERN.search(text):
        return "osmf_related", uncertain
    return "other", uncertain


def load_csv_rows(csv_path: Path) -> list[dict[str, str]]:
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        if "patient_id" in row:
            row["patient_id"] = normalize_patient_id(row["patient_id"])
    return rows


def build_cohort_rows(image_rows: Iterable[dict[str, str]]) -> list[CohortRow]:
    cohort_rows: list[CohortRow] = []
    for row in image_rows:
        diagnosis_group, diagnosis_uncertain = normalize_diagnosis(
            row.get("clinical_diagnosis", "")
        )
        cohort_rows.append(
            CohortRow(
                image_file=row.get("image_file", ""),
                report_id=row.get("report_id", ""),
                patient_id=row.get("patient_id", ""),
                diagnosis_group=diagnosis_group,
                diagnosis_uncertain=diagnosis_uncertain,
                age=row.get("age", ""),
                gender=row.get("gender", ""),
                location=row.get("location", ""),
                magnification=row.get("magnification", ""),
                clinical_diagnosis=row.get("clinical_diagnosis", ""),
                microscopic_findings=row.get("microscopic_findings", ""),
            )
        )
    return cohort_rows


def build_patient_id_audit_rows(rows: Iterable[CohortRow]) -> list[PatientIdAuditRow]:
    grouped: dict[str, dict[str, set[str] | int]] = defaultdict(
        lambda: {
            "raw_patient_ids": set(),
            "diagnosis_groups": set(),
            "report_ids": set(),
            "image_count": 0,
        }
    )

    for row in rows:
        bucket = grouped[row.patient_id]
        bucket["raw_patient_ids"].add(row.patient_id)
        bucket["diagnosis_groups"].add(row.diagnosis_group)
        bucket["report_ids"].add(row.report_id)
        bucket["image_count"] += 1

    audit_rows: list[PatientIdAuditRow] = []
    for patient_id, bucket in sorted(grouped.items()):
        raw_patient_ids = sorted(bucket["raw_patient_ids"])
        diagnosis_groups = sorted(bucket["diagnosis_groups"])
        report_ids = sorted(bucket["report_ids"])
        has_raw_id_collision = int(len(raw_patient_ids) > 1)
        has_mixed_diagnosis_group = int(len(diagnosis_groups) > 1)
        if not has_raw_id_collision and not has_mixed_diagnosis_group:
            continue
        audit_rows.append(
            PatientIdAuditRow(
                patient_id=patient_id,
                raw_patient_ids=" | ".join(raw_patient_ids),
                raw_patient_id_count=len(raw_patient_ids),
                diagnosis_groups=" | ".join(diagnosis_groups),
                diagnosis_group_count=len(diagnosis_groups),
                report_ids=" | ".join(report_ids),
                report_count=len(report_ids),
                image_count=int(bucket["image_count"]),
                has_raw_id_collision=has_raw_id_collision,
                has_mixed_diagnosis_group=has_mixed_diagnosis_group,
            )
        )
    return audit_rows


def write_cohort_csv(rows: Iterable[CohortRow], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    rows = list(rows)
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "image_file",
                "report_id",
                "patient_id",
                "diagnosis_group",
                "diagnosis_uncertain",
                "age",
                "gender",
                "location",
                "magnification",
                "clinical_diagnosis",
                "microscopic_findings",
            ],
        )
        writer.writeheader()
        for row in rows:
            writer.writerow(row.__dict__)


def write_patient_id_audit_csv(rows: Iterable[PatientIdAuditRow], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(PatientIdAuditRow.__dataclass_fields__.keys())
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row.__dict__)
