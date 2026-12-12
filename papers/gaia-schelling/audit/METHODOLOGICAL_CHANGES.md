# Methodological changes in the referee revision

Branch `referee-revision`. Baseline: `main` at `fb9ddd5` (numbers in `baseline_numbers.tex`).
Every change below is in code and covered by a test in `tests/test_gaia_dr4.py`; its effect on the
results is in `BASELINE_VS_REVISED.md`.

## 1. Six-event union with a shared stellar distance (`physics.ellipsoid_union_prob`)

- **Original.** `p_ell_any = 1 - prod_i (1 - P_i)`, with each event probability `P_i` marginalised
  over the star's distance posterior separately.
- **Problem.** A star has one distance. Marginalising each event separately and then multiplying
  treats the six timing matches as independent across distance draws, which they are not.
- **Revision.** `P = int [1 - prod_i (1 - q_i(d))] p(d | parallax) dd`, where `q_i(d)` is the fraction
  of event-i draws (event distance and date) whose arrival-window interval contains `d`. The
  integrand is a step function with breaks at the interval ends, so the integral is evaluated
  exactly against the distance CDF (no quadrature).
- **Event independence.** In the baseline, every event used the same random seed, which made the
  event-distance draws perfectly correlated across events. Event i now uses seed `+ i`: the six
  supernovae are different objects with independent distance measurements.
- **Validation.**
  - The single-event union equals the closed-form per-event probability to about 1e-17.
  - The union lies between the largest and the sum of the marginals.
  - An independent brute-force Monte Carlo with a shared distance draw agrees within 0.02.
- **Kept as a diagnostic.** The product formula (`p_ell_indep_w*`) on the Wow! field.

## 2. Gaia DR4 parallax bias (`joint.corrected_parallax`)

- **Original.** Catalogue parallax, global zero point 0. The query already downloaded
  `tentative_parallax_bias` but did not use it.
- **DR4 definition.** Bias = measured − true parallax (Lindegren et al. 2026, A&A,
  doi:10.1051/0004-6361/202661211), so corrected = parallax − bias. The recipe is called tentative;
  small-scale variations are not modelled.
- **Treatments.**
  - `none`: the original analysis.
  - `dr4_bias`: the primary treatment.
  - `dr4_bias_syst`: as `dr4_bias`, with |bias| added in quadrature to the parallax error.
- **Scope.** Controls use the primary treatment; the other two run on the Wow! field only.
- **Validation.** Sign-convention test; a missing bias model means no correction.

## 3. Radial-velocity classes (`joint.rv_classes`, query joined to `all_source_rvs`)

- **Finding.** In DR4 `gaia_source`, `radial_velocity` already holds the systemic velocity when an
  orbit solution exists (`radial_velocity_origin` = `rvs_two_body_orbit` / `nss_two_body_orbit`,
  `has_systemic_rv` = true). For those stars, no replacement is needed.
- **Classes.**
  1. Single star.
  2. Systemic RV from an orbit.
  3. RV-variable without a systemic solution, by the Katz et al. (2023) DR3 criterion:
     `rv_chisq_pvalue <= 0.01`, `rv_renormalised_gof > 4`, `rv_nb_transits >= 10`. The p-value lives
     in `all_source_rvs`, hence the left join.
- **Analysis.** The joint test is reported with and without class 3, for the Wow! field and for
  every control field.

## 4. Frequency versions (`lo_frame.frequency_versions`, `config.VELOCITY_SCENARIOS`)

- **Method.** All four published frequencies are rederived from the same printed second-LO value
  (120.185 MHz at the peak). They differ only in the zero point and the channel order.

  | Version | Zero point | Channel order |
  |---|---|---|
  | Kraus 1994 | 120.0 MHz | original |
  | Ehman 1997 | 119.9 MHz | original |
  | Méndez 2025 | 120.1 MHz | inverted |
  | Software zero point | 120.0 MHz | inverted |

  Each reproduces its published frequency to better than 0.6 kHz.
- **Frame of the older values.** The Ehman and Kraus values are sky (topocentric) frequencies,
  not heliocentric. Referee 1's "−10.5 km/s heliocentric" is the topocentric velocity of Ehman's
  value; the heliocentric value is −27.4 km/s.
- **Analysis.** All four run through the frame test, the Wow! field and every control field.
  A test ties the config values to the printout.

## 5. LO tracking diagnostics (`lo_frame.diagnostics`)

- **Excluded row.** Row 14 (03:06:49 UTC) is documented: 120.162 MHz between 120.167 and
  120.168 MHz.
- **Robustness.** Fits are repeated with every row kept and with a soft-L1 robust loss.
- **Rotation-speed interval.** The baseline range (RMS within 20% of its minimum) was not a
  statistical interval. It is replaced by a profile-likelihood interval with rounding noise
  (sigma = 1/sqrt(12) kHz); the chi2/dof is reported with it.
- **Convention variants.** The rotation speed is refitted under:
  - pointing treated as coordinates of date;
  - the solar apex in B1950 rather than B1900;
  - no solar motion;
  - no Earth-rotation term;
  - all rows kept.

## 6. Control-field calibration (`run.cmd_summarize`)

- **Longitude subsets.** p-values against the l = 4–20 deg subset (referee 1's proposal) and the
  l > 0 subset, chosen before seeing the subset results.
- **Zero inflation.** The fraction of controls below 1e-8 is reported for every statistic.
- **Primary statistic.** Joint expectation, beam, 1-yr window, Méndez velocity. It was fixed in
  `config.PRIMARY_REACTION_WINDOW_YR` and `PRIMARY_VELOCITY` in the first pipeline commit
  `a131502`, before any result existed. All other statistics are secondary.

## 7. Beam-shape variant (`fields.membership_weight`, kind `beam_gdec`)

- **Variant.** A Gaussian in declination with FWHM 40', the beam size the observatory states
  (bigear.org history page: 8' x 40' at 1420 MHz), alongside the 8' Gaussian in RA.
- **Scope.** Run for the Wow! field and every control field.
- **Caveat.** No measured two-dimensional pattern is published.

## 8. Injection-recovery (`injection.py`)

- **Parallax bias.** Planted parallaxes carry the DR4 bias of their template star, and the
  pipeline removes it, as for real stars.
- **Threshold checks.**
  - Split-half false-alarm rate: thresholds set on random halves of the controls, evaluated on the
    other halves.
  - Bootstrap interval of the thresholds and the resulting recovery fractions.
- **Breakdowns.** Recovery by parallax S/N and by RV-error terciles.

## 9. Geometric checks (`geometry_checks.py`)

- **Stellar motion.** Radial and tangential motion of each RV star between emission and the DR4
  epoch (2017.5) shift its delay. These shifts are compared with the delay spread from the
  event-distance uncertainty.
- **Event direction.** The delay change per arcminute of event direction.
- **Doppler convention.** The difference between the radio and relativistic definitions at the
  signal velocity.

## 10. Text and bibliography

- **Hobart.** The "2010–2014 Hobart observations" phrase was wrong; it is replaced by the archival
  follow-up references.
- **Unverified claim removed.** The sentence that the older frequency estimates lay "near the
  centre of the receiver band" had no supporting calculation and is gone.
- **Bibliography.** Web references now use publisher/url, removing the double comma the AAS style
  produced with `howpublished`.
- **New references.** The DR4 parallax-bias paper, Katz et al. 2023, and the observatory page,
  each verified (Crossref for the two papers; HTTP 200 and quoted text for the page).
- **Crab error bar.** Checked and correct in config and in the typeset table. Referee 1's
  `_{0}` is a PDF text-extraction artefact.
