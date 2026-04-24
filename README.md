# OSF1 OMVIS Experiments

This repository contains the experiment code and derived analysis tables for the OMVIS report-level vascular phenotyping study.

## Data

The raw OMVIS oral mucosal dermoscopy dataset is publicly available at https://dx.doi.org/10.21227/6502-EJ68.
Raw images and clinical metadata are not redistributed in this repository. The repository includes analysis code and derived, manuscript-level outputs generated from the public dataset.

## Layout

- `src/osf1_experiments/`: reusable Python modules.
- `scripts/`: command-line entry points for cohort construction, segmentation, feature extraction, table construction, and statistical analysis.
- `outputs/`: derived analysis tables and summary outputs used for manuscript reporting. Raw segmentation masks and local logs are excluded.

## Environment

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

If using `uv`:

```bash
uv sync
```

## Notes

The traditional vessel segmentation step expects local access to the OMVIS images and metadata. Update paths or provide command-line overrides as needed before rerunning the full pipeline.
