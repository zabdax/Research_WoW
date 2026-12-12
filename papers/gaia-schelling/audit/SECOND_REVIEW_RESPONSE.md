# Response to the second review (2026-12-12)

Verification of every claim in the second review against the code, the run-48934591141
outputs, and fresh Gaia DR4 archive queries (job records in `tmp/` during the work; the
systemic-velocity comparison itself is reproducible from `fields.COLUMNS`).

## Verdicts

| # | Claim | Verdict | Evidence / action |
|---|---|---|---|
| 1 | Systemic RVs not demonstrably used: `star_probabilities` uses `radial_velocity`, never `radial_velocity_sys`; `radial_velocity_origin` retrieved but unused | **Correct** | Archive check of all 14 `has_systemic_rv` sources in the Wow! fields: `gaia_source.radial_velocity` equals `radial_velocity_sys` exactly only for `rvs_two_body_orbit` origins (9 sources); it differs for `nss_two_body_orbit` origins (4 sources, up to 6.7 km/s, e.g. source 6766173869034921856) and for one `all_source_rvs`-origin source. Fix: `joint.effective_rv` uses `radial_velocity_sys(_error)` wherever `has_systemic_rv` and a finite systemic value exists; query now retrieves both columns. Impact on the Wow! primary statistic: zero at machine precision (all five differing sources have ~zero ellipsoid probability); the rerun nevertheless recalibrates everything. |
| 2 | Parallax systematics: per-source quadrature addition is not a calibrated correlated-systematic model; horn fields are smaller than the ~0.1 deg residual scale | **Correct, gap closed by sensitivity** | Added field-coherent common-mode variants: every parallax shifted by +/-0.02 mas (20 uas, above the documented small-scale residual scale) over both horns, computed for Wow! and every control field (`__plx_cm_p20/__plx_cm_m20`). Local check on run 48934591141: primary statistic 0.0020 -> 0.0016 (+0.02) / 0.0023 (-0.02). |
| 3 | Alternative treatments (Table 6 dashes) have no control calibration; abstract/results overstate them | **Correct** | Controls now run with `variants=True` (variant unions on RV-finite stars only; joint statistics identical, unit-tested). Uncorrected/systematic parallaxes, independent-events union, alternative supernova constants (`__altev`), common-mode shifts and the no-floor variant all get empirical p-values in Table 6. Text no longer claims more than the table shows. |
| 4 | Proper-motion validation: tangential bound computed, but probabilities recomputed with radial-distance shift only | **Correct** | `geometry_checks` now propagates each star to its emission epoch in full (distance from RV, direction from proper motion) and recomputes the union; radial and tangential delay shifts are reported separately. On run 48934591141: max radial 1.78 yr, max tangential 0.83 yr; full propagation changes no ellipsoid probability by more than 0.0039 and the joint contribution 0.00195 -> 0.00195 (1 yr). |
| 5 | 0.5 km/s RV error floor undocumented in `physics.rv_match_prob` | **Correct** | Now an explicit config choice (`RV_ERROR_FLOOR_KMS`, stated in the paper) with a no-floor statistic (`__nofloor`) computed and control-calibrated. Local check: Wow! primary statistic identical with/without the floor; the Cas A star's Kraus p_rv changes 0.28 -> 0.14, still no candidate. |
| 6a | Kraus wording: 2.7 tolerances is not "within tolerance", so "leaves the LSR open" is misleading | **Correct** | Text now states the LSR is the nearest tested frame for the uncorrected 1994 value but remains 2.7x the nominal tolerance, in abstract, frame section, discussion and conclusions. |
| 6b | "Any frame a sender could share" overclaims four tested conventions; software zero point is not a published version | **Correct** | Abstract/introduction/sections/conclusions now say "the four tested shared-frame conventions" and "the three published frequency versions plus a software-zero-point sensitivity case" throughout. |
| 7 | Injection overall fractions are an equal-event-weight mixture; "removes the most specific surviving version" overstates a 31%/26% completeness-weighted test | **Correct** | Equal weighting now stated where senders are planted; discussion softened to "no statistically unusual support ... among the sources with usable radial velocities", with the completeness-weighted recovery quoted. |
| 8 | Name `gaia_source` explicitly; `classprob_dsc_combmod_star` selection unexplained | **Correct, answered by data** | Paper now names `gaiadr4.gaia_source` and states that every classified radial-velocity source in the fields has DSC star probability 1 (1653 of 1657 sources classified; macro-generated counts), so no further cut is needed. |
| 9 | Cite the exact Zenodo version DOI, not only the concept DOI | **Already satisfied** | `manuscript.tex` cites version DOI 10.5281/zenodo.25120683 (v2.0.0). A new version DOI must be minted for the revised release (owner go-ahead required; see HANDOFF section 10). |

Praise items re-verified against run 48934591141 outputs: shared-distance union
implementation and Monte Carlo test, parallax sign test, 999 controls, family-wise
min-p calibration, per-event injection recovery. No action needed.

## Code changes

- `config.py`: `RV_ERROR_FLOOR_KMS`, `PARALLAX_COMMON_SHIFT_MAS`, systemic-RV note.
- `fields.py`: query retrieves `radial_velocity_sys`, `radial_velocity_sys_error`.
- `joint.py`: `effective_rv`; floor parameter plumbing (`p_rv_nofloor_*`); variants for
  common-mode shifts and alternative supernova constants; `variant_rv_only` control mode;
  `__nofloor` summary statistics.
- `physics.py`: `rv_match_prob(..., floor=...)`.
- `geometry_checks.py`: effective RV; separate radial/tangential maxima; full-propagation
  recomputation (`*_after_full`, `max_abs_dp_ell_full`).
- `injection.py`: templates/completeness use effective RVs.
- `run.py`: control fields run with variants (RV-subset mode).
- `tests/test_gaia_dr4.py`: 4 new tests (systemic use, floor, subset-variant identity,
  full propagation). 32 tests pass locally.
- `make_numbers.py`: calibrated p-value macros for every Table 6 row; systemic and
  classification audit macros; full-propagation geometry macros; `RvFloor`, `PlxCmShift`.
- `manuscript.tex`: wording fixes above; Table 6 dashes replaced by calibrated p-values;
  new common-mode and no-floor rows.

## Rerun

Full `gaia-schelling` workflow run **48966157694** on the revised code (all 60 control
chunks, Wow! field, injections; 908 of 1,000 control fields completed, 92 failed on
archive-aborted queries and excluded). All manuscript numbers regenerate from that run;
no number from run 48934591141 is carried over.

Headline values from run 48966157694:

- Primary statistic: 0.0020 expected joints, control median 0.00086, p = 0.30.
- Every alternative treatment now control-calibrated (Table 6): uncorrected parallaxes
  p = 0.22, bias-as-systematic p = 0.36, independent-events p = 0.30, alternative
  supernova constants p = 0.37, common-mode +0.02 mas p = 0.37 / -0.02 mas p = 0.25,
  no RV floor p = 0.30.
- Systemic audit in the rerun's own star table: 14 systemic sources, 5 whose consolidated
  catalogue RV differs from `radial_velocity_sys` (macro `NSysDiff`) — the same five
  identified by the direct archive query before the fix.
- Full-propagation geometry: max radial delay shift 1.8 yr, tangential 0.83 yr; joint
  contribution 0.00195 -> 0.00195 (1 yr window).
- Family-wise calibration over the enlarged statistic family: 228 statistics, minimum
  Wow! p = 0.015, family-wise p = 0.39.
- Completeness-weighted injection recovery: 30% (1 yr) / 27% (10 yr) at 5% FAR.
