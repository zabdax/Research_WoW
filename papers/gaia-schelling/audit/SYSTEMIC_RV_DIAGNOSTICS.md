# Systemic radial-velocity diagnostics (Wow! horn fields)

Direct archive comparison (Gaia DR4 TAP, 2026-12-12) of `gaia_source.radial_velocity`
against `all_source_rvs.radial_velocity_sys` for every source with an orbital
velocity origin or `has_systemic_rv` in the two horn fields. Sources with
`has_systemic_rv` = true always had a finite systemic value in this sample, and
sources with `has_systemic_rv` = false never did. The pipeline uses the systemic
value (and its error) for the former group (`joint.effective_rv`).

| source_id | origin | has_systemic_rv | catalogue RV (km/s) | catalogue err | systemic RV (km/s) | systemic err |
|---|---|---|---|---|---|---|
| 6765735713651122304 | rvs_two_body_orbit | true | -83.061 | 2.178 | -83.061 | 2.178 |
| 6765737019321265792 | nss_two_body_orbit | true | 27.837 | 0.201 | 27.757 | 0.707 |
| 6765740141756864000 | nss_two_body_orbit | false | -28.146 | 0.180 | — | — |
| 6765767427690717440 | rvs_two_body_orbit | true | 75.025 | 4.338 | 75.025 | 4.338 |
| 6765777014057355904 | rvs_two_body_orbit | true | 20.444 | 4.415 | 20.444 | 4.415 |
| 6765782339816420736 | rvs_two_body_orbit | true | -18.029 | 2.546 | -18.029 | 2.546 |
| 6765793541091277312 | nss_non_linear_spectro | false | 0.509 | 2.498 | — | — |
| 6765968152982126464 | nss_two_body_orbit | true | -23.830 | 0.350 | -23.967 | 1.035 |
| 6765969802250274048 | nss_two_body_orbit | true | -18.255 | 0.104 | -18.512 | 0.378 |
| 6765984409438124928 | rvs_two_body_orbit | true | -10.093 | 1.994 | -10.093 | 1.994 |
| 6765991281385579648 | nss_two_body_orbit | false | -24.294 | 0.630 | — | — |
| 6766003272934318976 | nss_two_body_orbit | false | 45.285 | 1.048 | — | — |
| 6766007911499176192 | rvs_two_body_orbit | true | -25.491 | 2.031 | -25.491 | 2.031 |
| 6766009629488636160 | nss_two_body_orbit | false | -16.415 | 0.684 | — | — |
| 6766166138093145856 | rvs_two_body_orbit | true | 15.383 | 3.504 | 15.383 | 3.504 |
| 6766169745866201344 | rvs_two_body_orbit | true | -75.464 | 2.359 | -75.464 | 2.359 |
| 6766173834675193856 | rvs_two_body_orbit | true | -101.650 | 0.998 | -101.650 | 0.998 |
| 6766173869034921856 | nss_two_body_orbit | true | -50.612 | 1.152 | -57.304 | 1.757 |
| 6766188952960611328 | all_source_rvs | true | -1.770 | 1.166 | -0.966 | 2.660 |

Findings: for `rvs_two_body_orbit` origins the catalogue values are exact copies of
the systemic ones. For `nss_two_body_orbit` origins with a systemic solution (4 sources)
and one `all_source_rvs`-origin source, they differ (largest: source 6766173869034921856,
catalogue -50.612 ± 1.152 km/s vs systemic -57.304 ± 1.757 km/s). None of the five
differing sources contributes measurably to the Wow! joint statistic (ellipsoid
probabilities ~0), but the explicit systemic value is used regardless.
