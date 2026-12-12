# Response to the two referee reports

Pipeline run 48934591141 of the `gaia-schelling` workflow (commit `a24c273`: 63 jobs, 999 control
fields completed, 1 failed). Its derived outputs are archived in `data/gaia_dr4/run_48934591141/` of
Research_WoW-open. Every number below comes from that run, through
`make_numbers.py`. The full macro diff is in `BASELINE_VS_REVISED_numbers.md`; the code changes are
in `METHODOLOGICAL_CHANGES.md`.

Verdicts: **correct** (applied), **partly correct** (applied with a different treatment),
**not confirmed** (checked; explanation given).

## Referee 1

### 1. Dependence on the channel-order inversion — correct

- **Verdict.** Correct in substance; the frame of the velocity is not.
- **Frame of the older values.** Ehman's 1420.4556 MHz is a topocentric (sky) frequency. Its
  topocentric velocity is −10.5 km/s, which is the number the referee quoted; the heliocentric
  value is **−27.4 km/s**. It therefore does not sit on the LSR prediction (−10.3 km/s).
- **Reconstruction.** All four published versions come from the same printed value, 120.185 MHz:

  | Version | Zero point | Channel order | f_sky | v_helio |
  |---|---|---|---|---|
  | Kraus 1994 | 120.0 MHz | original | 1420.3556 MHz | −6.3 km/s |
  | Ehman 1997 | 119.9 MHz | original | 1420.4556 MHz | −27.4 km/s |
  | Méndez 2025 | 120.1 MHz | inverted | 1420.7256 MHz | −84.4 km/s |
  | Software zero point | 120.0 MHz | inverted | 1420.8256 MHz | −105.5 km/s |

- **Frame test per version.** Smallest offset from any shared frame:
  - Méndez 18.5x;
  - software 33.3x;
  - Ehman 7.3x (Earth-targeted);
  - **Kraus 2.7x (LSR): not excluded.**
- **Text change.** The abstract and conclusions now state the dependence explicitly. Every version
  that applies the documented 0.1 MHz oscillator correction still excludes all shared frames (≥7x);
  only the uncorrected 1994 value leaves the LSR open.
- **Can the inversion be checked from the printout?** No. The printout records one channel hit,
  and its running baseline removes broad Galactic HI emission. This is stated in the paper.
- **Gaia joint test.** Run for all four versions, including the 1,000 control fields.

  | Velocity | Primary statistic (1 yr) | p |
  |---|---|---|
  | Méndez | 0.002 | 0.32 |
  | Software | 0.00037 | 0.34 |
  | Ehman | 0.014 | 0.36 |
  | Kraus | 0.014 | 0.47 |

- **Cas A star 6765984508218291712** (−8.1 ± 0.3 km/s, P_ell = 1.00):
  - its velocity-match probability is 0.28 under Kraus and below 1e-6 under Ehman;
  - beam weight 0.08 caps its joint at 0.023;
  - the largest single-star joint under Kraus, 0.059, gives p = 0.34.

### 2. Galactic-longitude confounding in the controls — correct

- **Verdict.** The dependence is real. The ellipsoid statistic's median varies about fivefold
  across longitude.
- **Cause of the bimodal histogram.** Mainly stellar density, which falls away from the bulge
  direction: correlation with the number of sources is 0.93 (baseline run). Supernova angles
  contribute less.
- **Longitude-matched controls.** l = 4–20 deg (173 fields), as proposed, and l > 0 (653 fields).
  The Wow! field becomes, if anything, *less* unusual:
  - primary p: 0.32 → 0.51 (local) and 0.27 (l > 0);
  - ellipsoid 10 yr: 0.27 → 0.53.
- **Where it is reported.** Table 6 (robustness) and the Figure 2 caption.

### 3. Completeness framing — correct

- The abstract now states that only 4.3% of the beam-weighted sources have radial velocities.
- It gives the completeness-weighted recovery, 31% (26%), next to the conditional 62% (58%), and
  names the bias against faint K and M dwarfs.

### 4. The 265 km/s rotation fit — partly correct

- **Interval.** The old "258–272" range was not a statistical interval. With a rounding-noise
  likelihood, the 68% interval is **263.8–266.0 km/s**, with chi2/dof = 1.11 (95%: 262.8–267.3).
  The residual tilt of the 250 km/s fit is real: chi2/dof = 3.0, slope 5.1 kHz/h.
- **Coordinate effects are ruled out.**
  - Pointing taken as coordinates of date: 263 km/s.
  - Solar apex in B1950: 265 km/s.
  - Row 14 kept: 268 km/s.
- **Cause.** The slope constrains the size of the whole tracked vector. A pure rotation with no
  solar-motion term fits equally well at **246 km/s** (chi2/dof = 1.08). The printout cannot tell
  how the 1977 software split the vector between rotation and solar motion; IAU 1964 (250 km/s)
  lies between the two fits.
- **Earth rotation.** Dropping the diurnal term moves the fit to 342 km/s, so that term is required.
- **Trigonometric precision of the original software.** Not testable without the 1977 code; not
  claimed.

### 5. M-dwarf orbits and binaries — correct

- Section 6.2 now notes:
  - the faster habitable-zone orbits around low-mass stars;
  - the extra orbital velocity of unresolved binary hosts;
  - the spectral-type bias.
- The numerical range 50–100 km/s is not printed, because it is not computed in the pipeline.
- Binaries are now also handled in the analysis (Referee 2, section 7).

### Minor comments

- **Hobart 2010–2014: correct.** The dates were wrong. They are replaced by the archival follow-up
  references (no dates invented).
- **Crab lower error bar: not confirmed.** Config `(1.90, 0.18, 0.22)`, the typeset table and the
  calculation all use −0.18. The `_{0}` the referee saw is a PDF text-extraction artefact. An
  assertion now enforces non-zero errors.
- **Row 14: correct.** Documented (03:06:49 UTC; 120.162 MHz between 120.167 and 120.168 MHz).
  - Kept, it raises the Galactic-tracking rms to 0.81 kHz against 6.67–7.24 kHz for the others.
  - A robust soft-L1 fit gives the same ranking.
- **501 vs 532: correct.** 501 is the unweighted count of RV stars with weight > 0.5; 532 is the
  beam-weighted sum over all RV stars. The caption now says so, and an assertion checks the
  weighted counts.
- **p = 0.06 (now 0.10): correct.** The control distribution is zero-inflated (17% below 1e-8).
  Against longitude-matched controls it is 0.20. Both are stated in the table note.
- **Double commas: correct.** Fixed via publisher/url fields.
- **Reproducibility links.**
  - The public archive is https://github.com/zabdax/Research_WoW-open, with the derived outputs of
    the run in `data/gaia_dr4/run_48934591141/`.
  - Its Zenodo concept DOI is 10.5281/zenodo.23301789; release v2.0.0 is 10.5281/zenodo.25120683.

## Referee 2 (directive)

### Branch and commit discipline — applied

- All work is on `referee-revision`; `main` is unchanged.

### Phase 1, frequency reconstruction — done

- Row 14, robust fit and rotation-speed likelihood: see Referee 1, item 4.
- Quantisation: chi2/dof is 1.11 for the free fit and 3.0 for IAU 1964.
- Zero-point alternatives: see Referee 1, item 1. The paper states that the printout fixes neither
  the zero point nor the channel order.

### Phase 2, DR4 parallax systematics — done

- **Correction.** `tentative_parallax_bias` is applied as parallax − bias (bias = measured − true;
  Lindegren et al. 2026). In the Wow! field the bias is −0.041 to −0.058 mas.
- **Treatments compared.**

  | Treatment | Primary statistic |
  |---|---|
  | Uncorrected | 0.0025 |
  | Corrected (primary) | 0.0020 |
  | Bias as systematic | 0.0019 |

- **Candidates.** No star becomes a candidate under any treatment.
- **Not done.** A population-dependent distance prior; the EDSD prior is retained and discussed.

### Phase 3, radial velocities — done

- **Systemic velocities.** In DR4 `gaia_source`, `radial_velocity` already holds the systemic
  velocity when an orbit exists. That covers 13 RV stars near the field, beam weight 4.5.
- **RV-variable stars.** By the Katz et al. 2023 criterion, through a join to `all_source_rvs`:
  beam weight 6.5. Excluding them leaves the primary statistic at 0.002 (p = 0.32).
- **Doppler convention.** Radio versus relativistic at −84 km/s differs by 0.012 km/s, negligible
  against the 1.45 km/s tolerance.

### Phase 4, ellipsoid mathematics — correct, fixed

- **Union.** It is now the exact shared-distance union. Effect: the primary statistic is unchanged
  at 0.0020, because the shells rarely overlap.
- **Hidden correlation, found and fixed.** All six events had used the same random seed, which made
  their distance draws perfectly correlated.
- **Validation.**
  - Each single-event marginal matches to machine precision.
  - An independent shared-distance Monte Carlo agrees within 0.02.
- **Stellar motion during the light-travel time.**
  - Delay shifts reach 2.1 yr at most, which is 0.35 of the event-distance spread.
  - Recomputed with emission-epoch distances, no ellipsoid probability changes by more than 0.0013,
    and the contribution of the stars checked changes from 0.00195 to 0.00196.
- **Event position.** At most 0.9 yr per arcminute, so remnant-centre offsets are negligible.
- **Cas A date.** The expansion-convergence epoch is retained (no secure historical sighting) and
  stated as such; AD 1680 is the sensitivity case.

### Phase 5, statistical calibration — done

- **Primary statistic.** Fixed in config in the first pipeline commit `a131502`, before any result
  existed: beam, 1-yr window, Méndez velocity. All other statistics are secondary.
- **Family-wise calibration** (min-p over control fields, leave-one-out). Across 141 statistics the
  smallest Wow! p is 0.014. That minimum, or a smaller one, is reached by:

  | Family | Statistics | Family-wise p |
  |---|---|---|
  | All | 141 | 0.34 |
  | Strict tolerance | 81 | 0.69 |
  | Primary velocity, strict | 21 | 0.31 |

  The low individual p-values are therefore consistent with chance.
- **Two stars named in the paper.** They drive the lowest p-values, and both pass only the loose
  ±29.8 km/s orbit-uncorrected condition:
  - the Tycho K dwarf 6765794503164577024 under the Kraus/Ehman velocities;
  - 6765794709322804480 (870 pc, −78.7 km/s) under the Méndez/software velocities.
  Both are listed as follow-up targets.

### Phase 6, injection-recovery — done

- **Planting.** Senders now carry DR4 parallax bias, removed by the pipeline as for real stars.
- **Thresholds.** Split-half false-alarm rates are 5.3% and 1.1% against nominal 5% and 1%. The
  bootstrap range of recovery is 55–61% (10 yr, 5% FAR).
- **Recovery by precision (10 yr).**
  - Parallax S/N terciles: 20% to 90%.
  - RV-error terciles: 88% to 21%.
- **Completeness.** Conditional and completeness-weighted recovery are reported side by side.

### Phase 7, other components — done

- **Beam variant.** A Gaussian Dec beam (40' FWHM, the observatory's stated beamwidth) gives
  0.0017, p = 0.33.
- **EIRP.** The paper states it is a lower bound that says nothing about actual power or
  technology.
- **Anomaly layers.** Unchanged in method; every layer is within the control range.

### Phase 8, validation

- **Unit tests.** 28 tests.
  - Passed in CI at `a24c273` (astropy 8.0.3).
  - The tests touched since then pass locally (7 selected).
- **Assertions in `make_numbers.py`.** Non-zero event errors, probabilities in [0, 1], weighted
  counts consistent, completeness-weighted recovery ≤ conditional recovery.

### Not done, and why

- **Inversion check on other nights.** Needs the restricted 40,000-event Ohio SETI archive.
- **Population-dependent distance prior.** The EDSD prior is kept; the parallax-treatment spread
  bounds the effect.
- **Full 6D back-propagation of stellar positions.** Replaced by the first-order bound above:
  radial and tangential motion combined shift a delay by at most 0.35 of the event-distance spread,
  and the recomputed probabilities change by at most 0.0013.

## Provenance notes

- `summary_v2` is the CI summary plus the family-wise calibration, recomputed locally by the same
  `summarize` code from the downloaded control records. All 156 per-statistic p-values are
  identical to CI.
- `geometry_checks.json` was recomputed locally from the CI star table after fixing a unit error
  (km/s x yr was converted to kpc 1,000x too large). The CI copy is kept as
  `geometry_checks.ci_unfiltered.json`.
