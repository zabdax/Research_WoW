# Third audit (final scientific audit, 2026-12-12)

Scope: independent verification of the v2.1.0 manuscript/code/run_48966157694, correction of
scientifically justified issues, and a full rerun (run **48981070462**, branch `final-audit`).
The v2.1.0 release and its outputs are preserved unchanged; all new outputs live in run
48981070462. Baseline correspondence was checked first: every headline number quoted for
v2.1.0 (primary 0.002024, control median 0.000860, p = 0.297; 908/92 controls; familywise
228 statistics, min p 0.0154, familywise p 0.3905; injection 61.8%/59.1% conditional and
30.3%/27.0% completeness-weighted; geometry maxima 2.07/1.78/0.83 yr) reproduces exactly
from the archived run_48966157694 outputs.

Status key: **Resolved** / **Partially resolved** / **Unresolved** / **Not applicable**.

## Priority 1 — Radial-velocity likelihood: Resolved (changed)

- Concern: the old implementation folded the 1 km/s signal uncertainty into the acceptance
  width (tolerance 1.45 km/s) and convolved only the stellar error; injections drew the
  latent sender velocity with the same 1 km/s, raising a double-counting question.
- Derivation (Deliverable B, below): with independent Gaussian measurements of both true
  velocities, P(|v*_true − v_sig_true| ≤ δ | both observations) =
  Φ((δ−D)/s) − Φ((−δ−D)/s), s = √(s*² + σ_sig²), δ = half channel (1.055 km/s). Two limits
  expose the old form: as σ_sig → ∞ at D = 0 the old form tends to 1 (certain match from an
  infinitely uncertain signal — incoherent), the derived form tends to 0; as both errors
  → 0 both tend to the acceptance indicator. The injection draw of the latent velocity from
  N(v_sig_obs, σ_sig²) is the posterior predictive for a sender consistent with the observed
  signal and is retained; the observed stellar RV is now generated with the same floored
  total stellar uncertainty the detector assumes (`injection.plant`), so simulation and
  detector share one measurement model and each uncertainty enters exactly once.
- Tests: closed form vs independent Monte Carlo (400k draws, agreement < 0.004),
  zero-error limits, centred/offset/boundary behaviour (`test_rv_match_prob_*`).
- Quantitative effect (same star table, old vs new likelihood): every expected joint count
  scales by 0.72–0.80 (primary 0.00202 → 0.00155); far-tail probabilities rise slightly
  (e.g. the 870 pc star under Méndez: 0.00046 → 0.0027); Cas A star under Kraus:
  0.280 → 0.262 floored, 0.249 unfloored (floor effect now small because σ_sig dominates).
  No candidate appears or disappears; p-values move only through refreshed volumes.
- Remaining limitation: Gaussian errors and a top-hat half-channel acceptance are stated
  model assumptions; non-Gaussian tails would rescale probabilities (manuscript notes this).

## Priority 2 — Parallax uncertainty calibration: Resolved as sensitivity (no correction applied)

- DR4 guidance (Hernández et al. 2026, §7.4, verified in the primary text): formal DR4
  astrometric uncertainties are generally underestimated by a moderate factor, usually
  1.05–1.3 (quasar parallaxes; bright-star binaries/clusters); no general prescription is
  given. No DR2/DR3 factor was transferred.
- Implemented exactly that documented range as multiplicative sensitivity variants
  f = 1.05 / 1.15 / 1.30 applied to every parallax error in Wow! and all controls.
  Primary-statistic p-values: 0.32 / 0.33 / 0.33 (values 0.0015 / 0.0015 / 0.0014). The
  primary analysis keeps published errors, as the documentation prescribes no correction.
- Limitation: a uniform factor is a bracket, not the (unknown) per-source inflation;
  effects are negligible here because contributing stars are mostly high-S/N.

## Priority 3 — Spatially correlated parallax systematics: Partially resolved

- Footprint correction: the weighted footprint per horn is ~8′ × 40′ (primary beam), horns
  ~38′ apart, query box 24′ × 44′ — not "far smaller than 0.1°" in declination or across
  the pair. Manuscript corrected.
- Added on top of the existing common-mode ±0.02 mas variants: horn-differential ±0.02 mas
  steps and linear RA/Dec ramps reaching ±0.02 mas at field edges, all computed in Wow! and
  every control (p = 0.35 / 0.30, 0.29, 0.35). Amplitude follows the ~10 µas small-scale
  residual scale discussed for DR4 (Lindegren et al. 2026).
- Remaining limitation (stated in the manuscript): these are labelled conservative
  sensitivities at a documented amplitude scale, not a validated covariance model; no
  public DR4 small-scale parallax covariance is available to us.

## Priority 4 — Systemic RV data quality: Resolved

- Whole path audited: query (now two-step, see Priority 7), `effective_rv`, `rv_classes`,
  counts, templates, completeness. Usable RV is now defined uniformly as finite effective
  velocity AND finite effective uncertainty (field summary counts, classes, injection
  templates, completeness). `source_id` uniqueness after horn merge is asserted in
  `analyse()` (raises on duplicates). `all_source_rvs` was verified to hold at most one row
  per source for the Wow! RV sample (archive GROUP BY check: zero duplicates), and
  `merge_rvs` asserts uniqueness on every merge.
- Diagnostic record: `audit/SYSTEMIC_RV_DIAGNOSTICS.md` (19 orbital-origin sources; the same
  5 catalogue/systemic discrepancies, largest 6.7 km/s). Rerun star table reproduces
  NSysStars = 14, NSysDiff = 5 through the generated macros.
- Fallback labelling: sources without a systemic solution use the catalogue value under the
  same code path in all fields; systemic velocity and error always come from the same
  `all_source_rvs` row.

## Priority 5 — Control failures / selection bias: Resolved

- Root cause: the single-query JOIN to all_source_rvs aborted in crowded fields. Failure
  analysis of run 48966157694: failure fraction 24.5% at 0° ≤ l < 4°, 13.3% at 4–20°,
  10.4% at −20–0°, 4.9% at 20–45° — a real density-correlated selection effect on the
  calibration sample (medians biased slightly low, p-values slightly conservative).
- Fix: two-step query (`run.query_box`): gaia_source spatial query first (no join), then
  all_source_rvs restricted to the ≤ ~1000 source_ids needing it. Live test on failed
  field ctl0120: step 1 succeeded (21,870 sources), step 2 took 11 s.
- Result in run 48981070462: **1000/1000 completed, 0 failed.** Every failure record from
  the old run remains in its archived `controls_all.jsonl.gz` with reason strings; the
  manuscript distinguishes intended/completed/failed counts via generated macros (now
  1000 of 1000). Controls are still random in the same (l, b) design; overlap between
  control fields is permitted by the original design and unchanged (fields are widely
  separated by construction at ≥ the horn-pair scale; effective-sample caveat unchanged
  from v2.1.0 and noted there).

## Priority 6 (audit §8) — Familywise calibration: Resolved (definition made precise)

- The stored family (now 312 core statistics) is exactly: 3 weighting schemes × the
  joint/timing/velocity/max statistics × 2 windows × 4 velocity versions × treatments,
  present identically in Wow! and every control. The 24 anomaly-layer metrics are **not**
  in the family; the manuscript now states they are separate exploratory comparisons with
  uncorrected p-values. (In v2.1.0 the family was 228 for the same reason.)
- Independent validation: a deliberately naive brute-force recomputation (per-statistic
  leave-one-out pseudo-Wow p-values) reproduces all three stored families exactly
  (all: min p 0.01540, familywise 0.39054 on the old run). Ties share ranks by the
  ≥-count construction; the +1 correction is the standard finite-sample form. Finite-count
  granularity at n = 1000 is ~0.001 in p, immaterial against 0.37.
- New run: 312 statistics, min raw p = 0.0140, familywise p = 0.37.

## Priority 7 (audit §9) — Stellar motion / ellipsoid geometry: Resolved (independently verified)

- `geometry_checks.propagate` extracted and unit-tested against astropy
  `apply_space_motion`: over 3000 yr back-propagation the manual first-order form agrees
  with astropy's exact space motion to ≤0.018″ on the sky and ≤1.2×10⁻⁷ kpc in distance
  for the 41 contributing stars; ellipsoid-probability differences < 10⁻⁶.
- Sign conventions verified in the same comparison (approaching star was farther; pmra*
  includes cos δ). Radial (≤1.78 yr) and tangential (≤0.83 yr) delay shifts remain small
  against event-distance spreads; full propagation changes no probability by >0.0039.
  Event-position (angular) uncertainty is reported separately (≤0.91 yr per arcminute) and
  is not conflated with event-distance uncertainty.

## Priority 8 (audit §10) — Historical reconstruction: Not applicable (verified, unchanged)

- Independent checks: frame predictions reproduced via astropy frame transforms (LSR exact
  to 10⁻¹³ km/s; GSR within 0.03 km/s of current astropy defaults — the paper pins cited
  constants by design); Earth-targeted prediction matches the `wow_velocity` convention to
  10⁻⁴ km/s; LO fits and frequency versions reproduce Méndez/Ehman/Kraus published values.
- Wording already correct in v2.1.0 (265 km/s as projected tracking-vector constraint;
  Kraus 2.7 tolerances = nearest frame, outside nominal tolerance; four tested conventions;
  channel-order caveat). No change made.

## Priority 9 (audit §11) — Injection-recovery: Resolved (rerun under the coherent likelihood)

- 24,000 injections (2000 per event-window), same equal-event design, now generated with
  the detector's floored stellar uncertainty and posterior latent velocities.
- Results: conditional recovery 62.5% (1 yr) / 58.7% (10 yr); completeness-weighted
  30.7% / 27.1% at 5% FAR (1% FAR numbers in the paper's Table 8). Split-half and bootstrap
  threshold checks are regenerated by the pipeline and reported in the manuscript.
- The equal-weighting caveat and the "does not exclude the remaining ~70%" limitation are
  stated in the manuscript (unchanged in substance).

## Priority 10 (audit §12) — Broader assumptions

- Distance posterior: EDSD length-scale sensitivity checked locally (L = 0.8 / 1.35 / 2.5
  kpc): primary statistic identical at printed precision (contributors are high-S/N, prior
  negligible; low-S/N stars contribute ~0 jointly). High-S/N branch and grid verified by
  existing tests. Status: resolved by demonstration; limitation (prior choice immaterial
  here, not in general) noted.
- Shared-distance union: single-event identity, bounds, and shared-distance Monte Carlo
  tests pass (unchanged code path). Resolved.
- Binaries: systemic-first velocities; RV-variable exclusion reported (p = 0.32). Resolved.
- Beam: assumed separable model, never presented as measured; Gaussian-Dec variant
  calibrated (p = 0.32). Horn query boxes do not overlap; merged-source uniqueness asserted.
- Supernova constants: unchanged, primary-source verified in config; alternative
  SN 1006/Cas A parameters applied consistently to Wow! and controls via the `__altev`
  variant (p = 0.39) and the separate alt-events Wow! analysis. Resolved.

## Priority 11 (audit §13) — Software/reproducibility: Resolved

- New run directory `results/gaia_dr4/run_48981070462/` (working repo) and archived
  `data/gaia_dr4/run_48981070462/` (open repo); v2.1.0 preserved.
  TAP provenance per query (endpoint, ADQL, job URL, retrieval time) written by `tap.py`;
  environment versions recorded; seeds fixed in config; failed-query records retained.
- Full test suite: 36 tests pass locally and in CI (wow-field job) and in the open repo.
- Code changes were committed before dispatch (`0566dfa`); the manuscript numbers are
  generated from the run artifacts only.

## Deliverable B — Derivations

**RV likelihood.** Let v* be a star's true systemic velocity and u the signal's true
velocity. Measurements: x = v* + ε*, ε* ~ N(0, s*²) (s* = max(σ_cat, floor)), and
y = u + ε_sig, ε_sig ~ N(0, σ_sig²), σ_sig = 1 km/s, independent. Under the sender
hypothesis the signal fell in the detected channel iff |v* − u| ≤ δ with δ = half the
channel width (1.055 km/s); for the orbit-uncorrected variant δ = 29.78 km/s bounds the
planet's uncorrected orbital term. With flat priors, v* − u | (x, y) ~ N(x − y,
s*² + σ_sig²) (difference of two independent Gaussians), hence
P_match = Φ((δ − (x−y))/s) − Φ((−δ − (x−y))/s), s = √(s*² + σ_sig²). Each uncertainty
enters once; δ is a physical interval, not an uncertainty. Injection: draw u from its
posterior N(y, σ_sig²) given the actual observation y, set the sender's v* = u, draw the
observed stellar velocity x ~ N(v*, s*²) with the template's floored s* — the same model
the detector inverts.

**Shared-distance union.** One stellar distance d ~ p(d|ϖ) is shared by all six events;
event uncertainties are independent across events (distinct objects/measurements). With
q_i(d) the fraction of event-i draws whose arrival interval contains d,
P(any|ϖ) = ∫ [1 − Π_i (1 − q_i(d))] p(d|ϖ) dd, evaluated exactly because the integrand is
a step function of d (breaks at all interval ends; segment masses from the distance CDF).
Independence is conditional: shared d induces the only cross-event dependence.

**Injection model.** As above; event distance/date drawn from adopted uncertainties,
reaction lag uniform in the window, position beam-weighted from real RV stars nearest in
distance, parallax/velocity noise at template errors (velocity: floored total), DR4 bias
added to planted parallaxes and removed by the pipeline. Recovery = single-star joint
score above the control-set 95th/99th percentile of per-field maxima (5%/1% FAR per field),
with split-half and bootstrap threshold checks in the pipeline output.

**Uncertainty treatments.** Parallax-error inflation multiplies σ_ϖ by f ∈ {1.05, 1.15,
1.30} in the distance posterior only (documented DR4 §7.4 range; sensitivity, not
correction). Spatial variants shift parallaxes by common-mode, horn-step, or linear-ramp
patterns of documented small-scale amplitude (see Priority 3).

## Deliverable F — Results comparison

| Metric | v2.1.0 baseline | Final revised analysis | Explanation |
|---|---:|---:|---|
| Primary expected joint count | 0.00202 | 0.00155 | Coherent RV likelihood (×0.77 on identical stars) |
| Primary empirical p-value | 0.30 | 0.32 | Same null; 1000 vs 908 controls |
| Control median | 0.00086 | 0.00071 | Likelihood rescaling + recovered dense controls |
| Maximum individual probability (primary, 10 yr) | 0.014 | 0.010 | Likelihood rescaling |
| One-year injection recovery (cond. / compl.-weighted) | 61.8% / 30.3% | 62.5% / 30.7% | Consistent sim/detector model; thresholds rescale together |
| Ten-year injection recovery (cond. / compl.-weighted) | 59.1% / 27.0% | 58.7% / 27.1% | As above |
| Completeness-weighted recovery (headline) | 30% / 27% | 31% / 27% | Unchanged within noise |
| Number of completed controls | 908 | 1000 | Two-step TAP queries (no heavy join) |
| Minimum raw p-value | 0.0154 | 0.0140 | Larger family (312) |
| Familywise p-value | 0.39 | 0.37 | Same calibration, validated independently |

## Deliverable G — Publication-readiness verdict

**Ready for journal submission after minor revision — no further technical work is
required from this audit.** The one mathematically substantive correction (RV likelihood)
weakens nothing: it rescales expected counts by ~0.77, leaves every p-value in the
0.25–0.39 range, and leaves recovery fractions essentially unchanged because thresholds are
calibrated on the same controls. The control-sample selection bias (92 density-correlated
failures) is eliminated by construction (1000/1000). Remaining limitations are honestly
stated in the manuscript: Gaussian/top-hat velocity model, sensitivity-grade (not
covariance-grade) spatial systematics, 4.3% RV completeness, and the unverifiable
channel-order inversion. The conclusion remains the narrow null it always was — no
statistically unusual support for the specified synchronised hydrogen-line sender among
Gaia-RV-measurable stars — and claims neither an extraterrestrial nor a natural origin.
Remaining items are authorial: final read-through, journal formatting, and response to
real referees. (No numerical score is assigned, per instructions.)

## Minor polish items from the closing note

- Grammar ("they are excluded"): fixed.
- Missing parenthesis (§4.1): **not confirmed** — the parenthesis is present in both the
  TeX source and the rendered PDF (checked in the extracted text of v2.1.0, p. 5); no change.
- Cas A floor transparency: parenthetical added (0.26 floored vs 0.25 unfloored under the
  new likelihood; both macro-generated).
- URL line-break (Data availability): verified — break falls after "Research_", hyperlink
  annotation resolves to the correct URL.
- Table 4 Crab superscript: verified visually — +0.22/−0.18 render cleanly, no collision.
