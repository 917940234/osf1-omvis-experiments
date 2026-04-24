from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ProjectPaths:
    repo_root: Path
    omvis_root: Path
    metadata_dir: Path
    images_dir: Path
    experiments_root: Path
    outputs_root: Path
    paper_root: Path


def resolve_project_paths(repo_root: Path | None = None) -> ProjectPaths:
    root = (repo_root or Path(__file__).resolve().parents[3]).resolve()
    omvis_root = root / "OMVIS"
    experiments_root = root / "experiments"
    return ProjectPaths(
        repo_root=root,
        omvis_root=omvis_root,
        metadata_dir=omvis_root / "metadata",
        images_dir=omvis_root / "images",
        experiments_root=experiments_root,
        outputs_root=experiments_root / "outputs",
        paper_root=root / "paper",
    )
