from __future__ import annotations

import argparse
from pathlib import Path

from osf1_experiments.paths import resolve_project_paths
from osf1_experiments.traditional_segmentation import run_batch_segmentation


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Placeholder entrypoint for traditional vessel segmentation."
    )
    parser.add_argument(
        "--input-dir",
        type=Path,
        default=None,
        help="Optional override for the OMVIS image directory.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Optional override for the segmentation output directory.",
    )
    parser.add_argument(
        "--script-path",
        type=Path,
        default=None,
        help="Optional override for the traditional segmentation script path.",
    )
    parser.add_argument(
        "--resize",
        type=int,
        nargs=2,
        default=(512, 512),
        metavar=("WIDTH", "HEIGHT"),
        help="Resize dimensions passed to the traditional segmentation pipeline.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    paths = resolve_project_paths()
    input_dir = args.input_dir or paths.images_dir
    output_dir = args.output_dir or (paths.outputs_root / "segmentations" / "traditional_masks")
    script_path = args.script_path or (paths.repo_root / "血管预处理.py")
    print("Traditional segmentation entrypoint is running.")
    print(f"Input images: {input_dir}")
    print(f"Output masks: {output_dir}")
    print(f"Segmentation script: {script_path}")
    run_batch_segmentation(
        script_path=script_path,
        input_dir=input_dir,
        output_dir=output_dir,
        resize_dim=tuple(args.resize),
    )


if __name__ == "__main__":
    main()
