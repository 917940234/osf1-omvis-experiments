# OMVIS Stage-2 Analysis Report

## Question
This bundle evaluates whether the traditional-segmentation pipeline already supports a paper-centered report-level clinical analysis for OMVIS oral leukoplakia related vs OSMF related cases.

## Analysis Units
- Report-level main: 44 leukoplakia vs 36 OSMF reports
- Patient-level main: 33 leukoplakia vs 35 OSMF patients
- Report-level certain-only: 44 leukoplakia vs 14 OSMF reports
- Report-level lip-mucosa certain-only: 34 leukoplakia vs 14 OSMF reports

## Main Findings
1. The report-level full cohort remains directionally informative but does not produce FDR-significant morphology features by itself.
- `endpoint_branch_ratio`: p=0.04582, q=0.5229, Cliff's delta=-0.261, median diff=-2.52
- `width_cv`: p=0.08088, q=0.5229, Cliff's delta=0.229, median diff=0.004476
- `mean_vessel_width_mean`: p=0.1623, q=0.5229, Cliff's delta=0.183, median diff=0.02958

2. The strongest morphology result appears in the prespecified report-level lip-mucosa certain-only subset.
- `endpoint_branch_ratio`: p=0.002461, q=0.03445, Cliff's delta=-0.563, median diff=-7.845
- `branch_point_density_mean`: p=0.005645, q=0.03952, Cliff's delta=0.515, median diff=7.057e-05
- `skeleton_length_density_mean`: p=0.07877, q=0.3347, Cliff's delta=0.328, median diff=0.002158
- `segment_tortuosity_mean`: p=0.1098, q=0.3347, Cliff's delta=0.298, median diff=0.01251

3. Clinical terminology differences are stronger and more stable than morphology alone, especially at report level.
- `term_linear`: leukoplakia 40/44 vs OSMF 19/36, p=0.0002226, q=0.003117, direction=leukoplakia_enriched
- `term_ring_like`: leukoplakia 32/44 vs OSMF 12/36, p=0.0006423, q=0.004496, direction=leukoplakia_enriched
- `term_short_rod`: leukoplakia 0/44 vs OSMF 7/36, p=0.002628, q=0.01124, direction=osmf_enriched
- `term_wavy_like`: leukoplakia 30/44 vs OSMF 12/36, p=0.003211, q=0.01124, direction=leukoplakia_enriched
- `term_atypical_vessel`: leukoplakia 31/44 vs OSMF 14/36, p=0.006542, q=0.01832, direction=leukoplakia_enriched

4. Patient-level statistics are weaker for morphology but still support the same clinical-language direction as a robustness layer.
- `term_linear`: leukoplakia 32/33 vs OSMF 23/35, p=0.001339, q=0.01875, direction=leukoplakia_enriched
- `term_ring_like`: leukoplakia 26/33 vs OSMF 15/35, p=0.003133, q=0.02193, direction=leukoplakia_enriched
- `term_atypical_vessel`: leukoplakia 27/33 vs OSMF 17/35, p=0.005398, q=0.02519, direction=leukoplakia_enriched
- `term_wavy_like`: leukoplakia 24/33 vs OSMF 14/35, p=0.008075, q=0.02826, direction=leukoplakia_enriched

5. Traditional segmentation quality control is acceptable for an exploratory paper-ready round.
- 212 masks were checked.
- 4 images (1.89%) were flagged for heuristic review.
- 0 empty masks were found.

## Decision
The experiment set is sufficient to enter paper writing for an exploratory, report-level, explanation-first manuscript.

## Remaining Limits
- Morphology significance is concentrated in the lip-mucosa certain-only report-level subset, not the entire cohort.
- Term-feature association tests are mostly directional rather than FDR-significant, so they should stay secondary.
- Segmentation quality control is heuristic and qualitative; it is not a pixel-level validation study.
