from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import cv2
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from osf1_experiments.statistics import TARGET_GROUPS


@dataclass(frozen=True)
class SegmentationQcRow:
    image_file: str
    mask_file: str
    report_id: str
    patient_id: str
    diagnosis_group: str
    location: str
    vessel_area_fraction: float
    skeleton_length_density: float
    connected_component_count: float
    mean_vessel_width: float
    width_cv: float
    flag_empty_mask: int
    flag_low_area: int
    flag_high_area: int
    flag_low_skeleton_density: int
    flag_high_component_count: int
    flag_high_width_cv: int
    qc_flag_count: int
    qc_status: str


def _tukey_bounds(series: pd.Series) -> tuple[float, float]:
    q1 = float(series.quantile(0.25))
    q3 = float(series.quantile(0.75))
    iqr = q3 - q1
    lower = max(0.0, q1 - 1.5 * iqr)
    upper = q3 + 1.5 * iqr
    return lower, upper


def build_segmentation_qc_rows(
    image_feature_df: pd.DataFrame,
    cohort_df: pd.DataFrame,
) -> tuple[list[SegmentationQcRow], dict[str, float]]:
    merged_df = cohort_df.merge(image_feature_df, on="image_file", how="inner")
    thresholds = {
        "vessel_area_fraction_low": _tukey_bounds(
            pd.to_numeric(merged_df["vessel_area_fraction"], errors="coerce")
        )[0],
        "vessel_area_fraction_high": _tukey_bounds(
            pd.to_numeric(merged_df["vessel_area_fraction"], errors="coerce")
        )[1],
        "skeleton_length_density_low": _tukey_bounds(
            pd.to_numeric(merged_df["skeleton_length_density"], errors="coerce")
        )[0],
        "connected_component_count_high": _tukey_bounds(
            pd.to_numeric(merged_df["connected_component_count"], errors="coerce")
        )[1],
        "width_cv_high": _tukey_bounds(pd.to_numeric(merged_df["width_cv"], errors="coerce"))[1],
    }

    rows: list[SegmentationQcRow] = []
    for row in merged_df.to_dict(orient="records"):
        vessel_area_fraction = float(row["vessel_area_fraction"])
        skeleton_length_density = float(row["skeleton_length_density"])
        connected_component_count = float(row["connected_component_count"])
        mean_vessel_width = float(row["mean_vessel_width"])
        width_cv = float(row["width_cv"])
        flag_empty_mask = int(float(row.get("vessel_pixel_count", 0.0)) <= 0.0)
        flag_low_area = int(vessel_area_fraction < thresholds["vessel_area_fraction_low"])
        flag_high_area = int(vessel_area_fraction > thresholds["vessel_area_fraction_high"])
        flag_low_skeleton_density = int(
            skeleton_length_density < thresholds["skeleton_length_density_low"]
        )
        flag_high_component_count = int(
            connected_component_count > thresholds["connected_component_count_high"]
        )
        flag_high_width_cv = int(width_cv > thresholds["width_cv_high"])
        qc_flag_count = (
            flag_empty_mask
            + flag_low_area
            + flag_high_area
            + flag_low_skeleton_density
            + flag_high_component_count
            + flag_high_width_cv
        )
        rows.append(
            SegmentationQcRow(
                image_file=str(row["image_file"]),
                mask_file=str(row["mask_file"]),
                report_id=str(row["report_id"]),
                patient_id=str(row["patient_id"]),
                diagnosis_group=str(row["diagnosis_group"]),
                location=str(row["location"]),
                vessel_area_fraction=vessel_area_fraction,
                skeleton_length_density=skeleton_length_density,
                connected_component_count=connected_component_count,
                mean_vessel_width=mean_vessel_width,
                width_cv=width_cv,
                flag_empty_mask=flag_empty_mask,
                flag_low_area=flag_low_area,
                flag_high_area=flag_high_area,
                flag_low_skeleton_density=flag_low_skeleton_density,
                flag_high_component_count=flag_high_component_count,
                flag_high_width_cv=flag_high_width_cv,
                qc_flag_count=qc_flag_count,
                qc_status="review" if qc_flag_count > 0 else "pass",
            )
        )
    return rows, thresholds


def build_qc_summary_rows(
    qc_rows: list[SegmentationQcRow],
    thresholds: dict[str, float],
) -> list[dict[str, str]]:
    qc_df = pd.DataFrame([row.__dict__ for row in qc_rows])
    review_fraction = (
        float((qc_df["qc_status"] == "review").mean()) if not qc_df.empty else 0.0
    )
    summary_rows = [
        {"metric": "image_count", "value": str(int(len(qc_rows)))},
        {"metric": "review_image_count", "value": str(int((qc_df["qc_status"] == "review").sum()))},
        {"metric": "review_fraction", "value": f"{review_fraction:.8f}"},
        {"metric": "empty_mask_count", "value": str(int(qc_df["flag_empty_mask"].sum()))},
    ]
    for threshold_name, threshold_value in thresholds.items():
        summary_rows.append({"metric": threshold_name, "value": f"{threshold_value:.8f}"})
    for column_name in (
        "flag_low_area",
        "flag_high_area",
        "flag_low_skeleton_density",
        "flag_high_component_count",
        "flag_high_width_cv",
    ):
        summary_rows.append(
            {"metric": column_name, "value": str(int(pd.to_numeric(qc_df[column_name]).sum()))}
        )
    return summary_rows


def write_qc_rows(rows: list[SegmentationQcRow], output_csv: Path) -> None:
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with output_csv.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(SegmentationQcRow.__dataclass_fields__.keys()))
        writer.writeheader()
        for row in rows:
            writer.writerow(row.__dict__)


def write_summary_rows(rows: list[dict[str, str]], output_csv: Path) -> None:
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with output_csv.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["metric", "value"])
        writer.writeheader()
        writer.writerows(rows)


def _load_overlay_image(image_path: Path, mask_path: Path) -> np.ndarray:
    original = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
    mask = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)
    if original is None:
        raise ValueError(f"Unable to load image: {image_path}")
    if mask is None:
        raise ValueError(f"Unable to load mask: {mask_path}")
    resized = cv2.resize(original, (mask.shape[1], mask.shape[0]), interpolation=cv2.INTER_LINEAR)
    overlay = resized.copy()
    overlay[mask > 0] = (0, 0, 255)
    blended = cv2.addWeighted(resized, 0.7, overlay, 0.3, 0.0)
    return cv2.cvtColor(blended, cv2.COLOR_BGR2RGB)


def select_representative_examples(qc_rows: list[SegmentationQcRow]) -> list[SegmentationQcRow]:
    qc_df = pd.DataFrame([row.__dict__ for row in qc_rows])
    examples: list[SegmentationQcRow] = []
    for diagnosis_group in TARGET_GROUPS:
        group_df = qc_df[
            (qc_df["diagnosis_group"] == diagnosis_group) & (qc_df["qc_status"] == "pass")
        ].copy()
        if group_df.empty:
            group_df = qc_df[qc_df["diagnosis_group"] == diagnosis_group].copy()
        if group_df.empty:
            continue
        for quantile in (0.2, 0.5, 0.8):
            target_value = float(group_df["vessel_area_fraction"].quantile(quantile))
            match_idx = (
                (group_df["vessel_area_fraction"] - target_value).abs().sort_values().index[0]
            )
            match_row = group_df.loc[match_idx].to_dict()
            examples.append(SegmentationQcRow(**match_row))

    deduped: list[SegmentationQcRow] = []
    seen_images: set[str] = set()
    for row in examples:
        if row.image_file in seen_images:
            continue
        deduped.append(row)
        seen_images.add(row.image_file)
    return deduped[:6]


def render_segmentation_examples(
    qc_rows: list[SegmentationQcRow],
    images_dir: Path,
    masks_dir: Path,
    output_path: Path,
) -> list[dict[str, str]]:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    examples = select_representative_examples(qc_rows)
    if not examples:
        return []

    figure_rows: list[dict[str, str]] = []
    fig, axes = plt.subplots(2, 3, figsize=(12, 8))
    axes_flat = list(axes.flat)
    for axis in axes_flat[len(examples) :]:
        axis.axis("off")

    for axis, example in zip(axes_flat, examples):
        image_path = images_dir / example.image_file
        mask_path = masks_dir / example.mask_file
        overlay = _load_overlay_image(image_path, mask_path)
        axis.imshow(overlay)
        axis.set_title(
            f"{example.diagnosis_group}\narea={example.vessel_area_fraction:.3f}, qc={example.qc_status}"
        )
        axis.axis("off")
        figure_rows.append(
            {
                "image_file": example.image_file,
                "diagnosis_group": example.diagnosis_group,
                "vessel_area_fraction": f"{example.vessel_area_fraction:.8f}",
                "qc_status": example.qc_status,
            }
        )

    fig.suptitle("Representative Traditional Segmentation Overlays")
    fig.tight_layout()
    fig.savefig(output_path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return figure_rows


def write_example_rows(rows: list[dict[str, str]], output_csv: Path) -> None:
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        return
    with output_csv.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
