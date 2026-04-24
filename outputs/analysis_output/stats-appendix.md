# Stats Appendix

## Top Report-Level Morphology Results
### Main
| feature_name | n_leukoplakia | n_osmf | p_value | q_value | cliffs_delta |
| --- | --- | --- | --- | --- | --- |
| endpoint_branch_ratio | 44 | 36 | 0.0458189312892036 | 0.5229030881600188 | -0.2613636363636363 |
| width_cv | 44 | 36 | 0.0808783869485166 | 0.5229030881600188 | 0.2285353535353535 |
| mean_vessel_width_mean | 44 | 36 | 0.1622762674259033 | 0.5229030881600188 | 0.1830808080808081 |
| loop_area_fraction | 44 | 36 | 0.177757922587609 | 0.5229030881600188 | -0.1452020202020202 |
| branch_point_density_mean | 44 | 36 | 0.1867511029142924 | 0.5229030881600188 | 0.1729797979797979 |
| loop_component_count | 44 | 36 | 0.2499806867012036 | 0.5832882689694752 | -0.1237373737373737 |
| skeleton_length_density_mean | 44 | 36 | 0.321551052916699 | 0.622485011883922 | 0.130050505050505 |
| vessel_area_fraction_mean | 44 | 36 | 0.3557057210765268 | 0.622485011883922 | 0.1212121212121212 |

### Lip Mucosa Certain Only
| feature_name | n_leukoplakia | n_osmf | p_value | q_value | cliffs_delta |
| --- | --- | --- | --- | --- | --- |
| endpoint_branch_ratio | 34 | 14 | 0.0024609573235042 | 0.0344534025290594 | -0.5630252100840336 |
| branch_point_density_mean | 34 | 14 | 0.0056452675773068 | 0.0395168730411482 | 0.5147058823529411 |
| skeleton_length_density_mean | 34 | 14 | 0.0787668382876597 | 0.3347475493797145 | 0.3277310924369748 |
| segment_tortuosity_mean | 34 | 14 | 0.1097962575786028 | 0.3347475493797145 | 0.2983193277310924 |
| vessel_area_fraction_mean | 34 | 14 | 0.1314573106620291 | 0.3347475493797145 | 0.2815126050420168 |
| segment_tortuosity_p75 | 34 | 14 | 0.143463235448449 | 0.3347475493797145 | 0.2731092436974789 |
| end_point_density_mean | 34 | 14 | 0.1735079402009112 | 0.3470158804018224 | 0.2542016806722689 |
| connected_component_count_mean | 34 | 14 | 0.1999618542021322 | 0.3499332448537313 | 0.2394957983193277 |

## Patient-Level Robustness Check
### Main
| feature_name | n_leukoplakia | n_osmf | p_value | q_value | cliffs_delta |
| --- | --- | --- | --- | --- | --- |
| width_cv | 33 | 35 | 0.0525261521494191 | 0.7050881420164344 | 0.2744588744588744 |
| endpoint_branch_ratio | 33 | 35 | 0.128112613113707 | 0.7050881420164344 | -0.2155844155844155 |
| mean_vessel_width_mean | 33 | 35 | 0.1510903161463788 | 0.7050881420164344 | 0.2034632034632034 |
| loop_area_fraction | 33 | 35 | 0.2893229046187123 | 0.9627209160872038 | -0.1316017316017316 |
| loop_component_count | 33 | 35 | 0.4142291373592053 | 0.9627209160872038 | -0.1012987012987013 |
| branch_point_density_mean | 33 | 35 | 0.5977093479608278 | 0.9627209160872038 | 0.0753246753246753 |

### Certain Only
| feature_name | n_leukoplakia | n_osmf | p_value | q_value | cliffs_delta |
| --- | --- | --- | --- | --- | --- |
| endpoint_branch_ratio | 33 | 13 | 0.038113373358494 | 0.5335872270189167 | -0.3986013986013986 |
| branch_point_density_mean | 33 | 13 | 0.1756823348388635 | 0.7849531369358211 | 0.261072261072261 |
| largest_component_fraction_mean | 33 | 13 | 0.2941714312409791 | 0.7849531369358211 | 0.2027972027972027 |
| orientation_entropy_mean | 33 | 13 | 0.3055430700241319 | 0.7849531369358211 | 0.1981351981351981 |
| width_cv | 33 | 13 | 0.3172025253900906 | 0.7849531369358211 | 0.1934731934731934 |
| loop_area_fraction | 33 | 13 | 0.336408487258209 | 0.7849531369358211 | -0.1585081585081585 |

## Report-Level Term Differences
### Main
| term_name | leukoplakia_positive_n | leukoplakia_total_n | osmf_positive_n | osmf_total_n | p_value | q_value | enrichment_direction |
| --- | --- | --- | --- | --- | --- | --- | --- |
| term_linear | 40 | 44 | 19 | 36 | 0.0002226280170893 | 0.0031167922392515 | leukoplakia_enriched |
| term_ring_like | 32 | 44 | 12 | 36 | 0.0006422535527364 | 0.0044957748691551 | leukoplakia_enriched |
| term_short_rod | 0 | 44 | 7 | 36 | 0.0026277699828665 | 0.0112398441198634 | osmf_enriched |
| term_wavy_like | 30 | 44 | 12 | 36 | 0.0032113840342466 | 0.0112398441198634 | leukoplakia_enriched |
| term_atypical_vessel | 31 | 44 | 14 | 36 | 0.0065418464818424 | 0.0183171701491588 | leukoplakia_enriched |
| term_hairpin_like | 29 | 44 | 15 | 36 | 0.0422202531650664 | 0.0944381165679803 | leukoplakia_enriched |
| term_lumen_narrowing | 36 | 44 | 22 | 36 | 0.0472190582839901 | 0.0944381165679803 | leukoplakia_enriched |
| term_dot_like | 17 | 44 | 21 | 36 | 0.115039626219591 | 0.2013193458842843 | osmf_enriched |

### Certain Only
| term_name | leukoplakia_positive_n | leukoplakia_total_n | osmf_positive_n | osmf_total_n | p_value | q_value | enrichment_direction |
| --- | --- | --- | --- | --- | --- | --- | --- |
| term_linear | 40 | 44 | 7 | 14 | 0.0022293573115305 | 0.0245229304268363 | leukoplakia_enriched |
| term_ring_like | 32 | 44 | 4 | 14 | 0.0046682100795887 | 0.0256751554377382 | leukoplakia_enriched |
| term_atypical_vessel | 31 | 44 | 4 | 14 | 0.0104381681542582 | 0.0382732832322802 | leukoplakia_enriched |
| term_hairpin_like | 29 | 44 | 4 | 14 | 0.027860975712871 | 0.071615370123677 | leukoplakia_enriched |
| term_lumen_narrowing | 36 | 44 | 7 | 14 | 0.0325524409653077 | 0.071615370123677 | leukoplakia_enriched |
| term_wavy_like | 30 | 44 | 5 | 14 | 0.0574070248088 | 0.1052462121494667 | leukoplakia_enriched |
| term_white_background | 19 | 44 | 3 | 14 | 0.2093015544186386 | 0.3289024426578607 | leukoplakia_enriched |
| term_vascular_density_drop | 33 | 44 | 9 | 14 | 0.49963815094995 | 0.6283633139621685 | leukoplakia_enriched |

### Lip Mucosa Certain Only
| term_name | leukoplakia_positive_n | leukoplakia_total_n | osmf_positive_n | osmf_total_n | p_value | q_value | enrichment_direction |
| --- | --- | --- | --- | --- | --- | --- | --- |
| term_linear | 32 | 34 | 7 | 14 | 0.0012100935930943 | 0.0133110295240379 | leukoplakia_enriched |
| term_ring_like | 24 | 34 | 4 | 14 | 0.0107229539663007 | 0.058976246814654 | leukoplakia_enriched |
| term_atypical_vessel | 23 | 34 | 4 | 14 | 0.0236824483333697 | 0.0809302033837701 | leukoplakia_enriched |
| term_hairpin_like | 22 | 34 | 4 | 14 | 0.0294291648668255 | 0.0809302033837701 | leukoplakia_enriched |
| term_white_background | 18 | 34 | 3 | 14 | 0.0596344676219406 | 0.1311958287682693 | leukoplakia_enriched |
| term_lumen_narrowing | 27 | 34 | 7 | 14 | 0.0777305715110271 | 0.1425060477702164 | leukoplakia_enriched |
| term_wavy_like | 22 | 34 | 5 | 14 | 0.1088319677010375 | 0.1710216635302019 | leukoplakia_enriched |
| term_vascular_density_drop | 26 | 34 | 9 | 14 | 0.4804578874179512 | 0.660629595199683 | leukoplakia_enriched |

## Segmentation QC Summary
| metric | value |
| --- | --- |
| image_count | 212.0 |
| review_image_count | 4.0 |
| review_fraction | 0.01886792 |
| empty_mask_count | 0.0 |
| vessel_area_fraction_low | 0.0 |
| vessel_area_fraction_high | 0.09062433 |
| skeleton_length_density_low | 0.0 |
| connected_component_count_high | 357.5 |
| width_cv_high | 0.46485144 |
| flag_low_area | 0.0 |
| flag_high_area | 1.0 |
| flag_low_skeleton_density | 0.0 |
| flag_high_component_count | 1.0 |
| flag_high_width_cv | 2.0 |
