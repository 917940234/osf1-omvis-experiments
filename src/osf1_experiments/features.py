from __future__ import annotations

import csv
import math
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
from skimage.morphology import skeletonize


@dataclass(frozen=True)
class FeatureExtractionConfig:
    masks_dir: Path
    output_csv: Path


@dataclass(frozen=True)
class ImageFeatureRow:
    image_file: str
    mask_file: str
    mask_height: int
    mask_width: int
    pixel_count: int
    vessel_pixel_count: int
    vessel_area_fraction: float
    skeleton_pixel_count: int
    skeleton_length_density: float
    connected_component_count: int
    largest_component_fraction: float
    mean_vessel_width: float
    vessel_width_p25: float
    vessel_width_p50: float
    vessel_width_p75: float
    branch_point_count: int
    end_point_count: int
    branch_point_density: float
    end_point_density: float
    orientation_entropy: float
    width_cv: float
    endpoint_branch_ratio: float
    loop_component_count: int
    loop_area_fraction: float
    segment_tortuosity_mean: float
    segment_tortuosity_p75: float


Coord = tuple[int, int]
NEIGHBOR_OFFSETS: tuple[Coord, ...] = (
    (-1, -1),
    (-1, 0),
    (-1, 1),
    (0, -1),
    (0, 1),
    (1, -1),
    (1, 0),
    (1, 1),
)


def describe_feature_plan() -> list[str]:
    return [
        "vessel_area_fraction",
        "skeleton_length_density",
        "branch_point_density",
        "end_point_density",
        "mean_vessel_width",
        "vessel_width_p25",
        "vessel_width_p50",
        "vessel_width_p75",
        "connected_component_count",
        "largest_component_fraction",
        "orientation_entropy",
        "width_cv",
        "endpoint_branch_ratio",
        "loop_component_count",
        "loop_area_fraction",
        "segment_tortuosity_mean",
        "segment_tortuosity_p75",
    ]


def load_mask(mask_path: Path) -> np.ndarray:
    mask = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)
    if mask is None:
        raise ValueError(f"Unable to read mask: {mask_path}")
    return (mask > 0).astype(np.uint8)


def count_connected_components(binary_mask: np.ndarray) -> tuple[int, int]:
    num_labels, _, stats, _ = cv2.connectedComponentsWithStats(binary_mask, connectivity=8)
    if num_labels <= 1:
        return 0, 0
    component_areas = stats[1:, cv2.CC_STAT_AREA]
    return int(num_labels - 1), int(component_areas.max())


def compute_neighbor_count(binary_mask: np.ndarray) -> np.ndarray:
    kernel = np.ones((3, 3), dtype=np.uint8)
    neighbor_sum = cv2.filter2D(binary_mask, ddepth=-1, kernel=kernel, borderType=cv2.BORDER_CONSTANT)
    return neighbor_sum - binary_mask


def compute_branch_and_end_points(skeleton_mask: np.ndarray) -> tuple[int, int]:
    neighbor_count = compute_neighbor_count(skeleton_mask.astype(np.uint8))
    branch_point_count = int(np.sum((skeleton_mask == 1) & (neighbor_count >= 3)))
    end_point_count = int(np.sum((skeleton_mask == 1) & (neighbor_count == 1)))
    return branch_point_count, end_point_count


def compute_width_stats(binary_mask: np.ndarray) -> tuple[float, float, float, float, float]:
    distance_map = cv2.distanceTransform(binary_mask, cv2.DIST_L2, 5)
    widths = distance_map[binary_mask > 0] * 2.0
    if widths.size == 0:
        return 0.0, 0.0, 0.0, 0.0, 0.0
    mean_width = float(np.mean(widths))
    width_std = float(np.std(widths, ddof=0))
    width_cv = float(width_std / mean_width) if mean_width > 0 else 0.0
    return (
        mean_width,
        float(np.percentile(widths, 25)),
        float(np.percentile(widths, 50)),
        float(np.percentile(widths, 75)),
        width_cv,
    )


def compute_orientation_entropy(binary_mask: np.ndarray) -> float:
    grad_x = cv2.Sobel(binary_mask.astype(np.float32), cv2.CV_32F, 1, 0, ksize=3)
    grad_y = cv2.Sobel(binary_mask.astype(np.float32), cv2.CV_32F, 0, 1, ksize=3)
    magnitude = np.sqrt((grad_x ** 2) + (grad_y ** 2))
    valid = magnitude > 0
    if not np.any(valid):
        return 0.0
    angles = np.mod(np.arctan2(grad_y[valid], grad_x[valid]), np.pi)
    hist, _ = np.histogram(angles, bins=18, range=(0.0, np.pi), density=False)
    hist = hist.astype(np.float64)
    hist = hist / hist.sum()
    hist = hist[hist > 0]
    return float(-np.sum(hist * np.log2(hist)))


def compute_loop_metrics(binary_mask: np.ndarray) -> tuple[int, float]:
    vessel_pixel_count = int(np.sum(binary_mask))
    if vessel_pixel_count == 0:
        return 0, 0.0

    padded = np.pad(binary_mask, 1, mode="constant", constant_values=0)
    inverse = (1 - padded).astype(np.uint8)
    flood = inverse.copy()
    flood_mask = np.zeros((flood.shape[0] + 2, flood.shape[1] + 2), dtype=np.uint8)
    cv2.floodFill(flood, flood_mask, (0, 0), 2)
    holes_padded = (flood == 1).astype(np.uint8)
    holes = holes_padded[1:-1, 1:-1]
    hole_area = int(np.sum(holes))
    if hole_area == 0:
        return 0, 0.0

    _, vessel_labels = cv2.connectedComponents(binary_mask, connectivity=8)
    hole_count, hole_labels = cv2.connectedComponents(holes, connectivity=8)
    touching_components: set[int] = set()
    kernel = np.ones((3, 3), dtype=np.uint8)

    for hole_idx in range(1, hole_count):
        hole_mask = (hole_labels == hole_idx).astype(np.uint8)
        dilated = cv2.dilate(hole_mask, kernel, iterations=1)
        labels = np.unique(vessel_labels[dilated > 0])
        touching_components.update(int(label) for label in labels if label > 0)

    loop_area_fraction = float(hole_area / vessel_pixel_count) if vessel_pixel_count else 0.0
    return len(touching_components), loop_area_fraction


def build_neighbor_map(skeleton_mask: np.ndarray) -> dict[Coord, list[Coord]]:
    points = np.argwhere(skeleton_mask > 0)
    height, width = skeleton_mask.shape
    neighbor_map: dict[Coord, list[Coord]] = {}
    for row, col in points:
        coord = (int(row), int(col))
        neighbors: list[Coord] = []
        for d_row, d_col in NEIGHBOR_OFFSETS:
            next_row = row + d_row
            next_col = col + d_col
            if 0 <= next_row < height and 0 <= next_col < width and skeleton_mask[next_row, next_col]:
                neighbors.append((int(next_row), int(next_col)))
        neighbor_map[coord] = neighbors
    return neighbor_map


def edge_key(left: Coord, right: Coord) -> tuple[Coord, Coord]:
    return tuple(sorted((left, right)))  # type: ignore[return-value]


def edge_length(left: Coord, right: Coord) -> float:
    delta_row = abs(left[0] - right[0])
    delta_col = abs(left[1] - right[1])
    return math.sqrt(2.0) if delta_row == 1 and delta_col == 1 else 1.0


def extract_skeleton_segments(skeleton_mask: np.ndarray) -> list[list[Coord]]:
    neighbor_map = build_neighbor_map(skeleton_mask)
    if not neighbor_map:
        return []

    node_coords = {coord for coord, neighbors in neighbor_map.items() if len(neighbors) != 2}
    visited_edges: set[tuple[Coord, Coord]] = set()
    segments: list[list[Coord]] = []

    for node in sorted(node_coords):
        for next_coord in neighbor_map[node]:
            current_edge = edge_key(node, next_coord)
            if current_edge in visited_edges:
                continue

            path = [node, next_coord]
            visited_edges.add(current_edge)
            previous = node
            current = next_coord

            while current not in node_coords:
                candidates = [coord for coord in neighbor_map[current] if coord != previous]
                if not candidates:
                    break
                unvisited = [coord for coord in candidates if edge_key(current, coord) not in visited_edges]
                next_step = unvisited[0] if unvisited else candidates[0]
                next_edge = edge_key(current, next_step)
                if next_edge in visited_edges and next_step in path:
                    break
                visited_edges.add(next_edge)
                path.append(next_step)
                previous, current = current, next_step

            if len(path) >= 2 and path[-1] in node_coords:
                segments.append(path)

    return segments


def compute_segment_tortuosity_stats(skeleton_mask: np.ndarray) -> tuple[float, float]:
    tortuosities: list[float] = []
    for path in extract_skeleton_segments(skeleton_mask):
        geodesic_length = 0.0
        for left, right in zip(path[:-1], path[1:]):
            geodesic_length += edge_length(left, right)
        if geodesic_length < 10.0:
            continue
        start = np.array(path[0], dtype=np.float64)
        end = np.array(path[-1], dtype=np.float64)
        chord_length = float(np.linalg.norm(end - start))
        if chord_length <= 1e-6:
            continue
        tortuosities.append(geodesic_length / chord_length)

    if not tortuosities:
        return 0.0, 0.0
    tortuosity_array = np.asarray(tortuosities, dtype=np.float64)
    return float(np.mean(tortuosity_array)), float(np.percentile(tortuosity_array, 75))


def extract_features_from_mask(mask_path: Path) -> ImageFeatureRow:
    binary_mask = load_mask(mask_path)
    pixel_count = int(binary_mask.size)
    vessel_pixel_count = int(np.sum(binary_mask))
    vessel_area_fraction = float(vessel_pixel_count / pixel_count) if pixel_count else 0.0

    skeleton_mask = skeletonize(binary_mask > 0).astype(np.uint8)
    skeleton_pixel_count = int(np.sum(skeleton_mask))
    skeleton_length_density = float(skeleton_pixel_count / pixel_count) if pixel_count else 0.0

    connected_component_count, largest_component_area = count_connected_components(binary_mask)
    largest_component_fraction = (
        float(largest_component_area / vessel_pixel_count) if vessel_pixel_count else 0.0
    )

    mean_vessel_width, width_p25, width_p50, width_p75, width_cv = compute_width_stats(binary_mask)
    branch_point_count, end_point_count = compute_branch_and_end_points(skeleton_mask)
    branch_point_density = float(branch_point_count / pixel_count) if pixel_count else 0.0
    end_point_density = float(end_point_count / pixel_count) if pixel_count else 0.0
    orientation_entropy = compute_orientation_entropy(binary_mask)
    endpoint_branch_ratio = float(end_point_count / max(branch_point_count, 1))
    loop_component_count, loop_area_fraction = compute_loop_metrics(binary_mask)
    segment_tortuosity_mean, segment_tortuosity_p75 = compute_segment_tortuosity_stats(skeleton_mask)

    image_file = mask_path.name.replace("_preprocessed", "")
    return ImageFeatureRow(
        image_file=image_file,
        mask_file=mask_path.name,
        mask_height=int(binary_mask.shape[0]),
        mask_width=int(binary_mask.shape[1]),
        pixel_count=pixel_count,
        vessel_pixel_count=vessel_pixel_count,
        vessel_area_fraction=vessel_area_fraction,
        skeleton_pixel_count=skeleton_pixel_count,
        skeleton_length_density=skeleton_length_density,
        connected_component_count=connected_component_count,
        largest_component_fraction=largest_component_fraction,
        mean_vessel_width=mean_vessel_width,
        vessel_width_p25=width_p25,
        vessel_width_p50=width_p50,
        vessel_width_p75=width_p75,
        branch_point_count=branch_point_count,
        end_point_count=end_point_count,
        branch_point_density=branch_point_density,
        end_point_density=end_point_density,
        orientation_entropy=orientation_entropy,
        width_cv=width_cv,
        endpoint_branch_ratio=endpoint_branch_ratio,
        loop_component_count=loop_component_count,
        loop_area_fraction=loop_area_fraction,
        segment_tortuosity_mean=segment_tortuosity_mean,
        segment_tortuosity_p75=segment_tortuosity_p75,
    )


def extract_features_from_directory(masks_dir: Path) -> list[ImageFeatureRow]:
    feature_rows: list[ImageFeatureRow] = []
    for mask_path in sorted(masks_dir.glob("*_preprocessed.png")):
        feature_rows.append(extract_features_from_mask(mask_path))
    return feature_rows


def write_image_features_csv(rows: list[ImageFeatureRow], output_csv: Path) -> None:
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with output_csv.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(ImageFeatureRow.__dataclass_fields__.keys()))
        writer.writeheader()
        for row in rows:
            writer.writerow(row.__dict__)
