from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType


def load_segmentation_module(script_path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location("traditional_vessel_module", script_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load segmentation script from: {script_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_batch_segmentation(
    script_path: Path,
    input_dir: Path,
    output_dir: Path,
    resize_dim: tuple[int, int] = (512, 512),
) -> None:
    module = load_segmentation_module(script_path)
    if not hasattr(module, "process_batch_images"):
        raise AttributeError("The segmentation script does not define process_batch_images.")
    output_dir.mkdir(parents=True, exist_ok=True)
    module.process_batch_images(
        str(input_dir),
        str(output_dir),
        resize_dim=resize_dim,
    )
