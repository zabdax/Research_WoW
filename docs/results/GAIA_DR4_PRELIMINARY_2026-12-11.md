# Gaia DR4 joint Schelling test: preliminary local results (11 Dec 2026)

**Status: PRELIMINARY.** These results cover only subsets of the field: stars with radial velocities and precise nearby stars. The full ellipsoid pass over all stars, and the control-field calibration of about 1,000 fields, run in GitHub Actions (`.github/workflows/gaia-schelling.yml`). **No significance can be stated until the controls are in.** The event distances and dates in `research/gaia_dr4/config.py` are still tagged `verify`.

## Data

Gaia DR4 `gaiadr4.gaia_source`, async TAP query to ESA, 11 Dec 2026. Query provenance is in `results/gaia_dr4/wow/*.provenance.json`. Each query box is 24′ (RA) × 44′ (Dec) per horn, centred on the mean of the three localisation versions.

| | Positive horn | Negative horn |
|---|---|---|
| Stars in box | 20,261 | 18,138 |
| With DR4 RV | 868 | 789 |
| Beam-weighted stars (Big Ear 8′ FWHM in RA, ±20′ Dec) | 6,564 | 5,842 |
| Beam-weighted RV stars | 276 | 256 |
| Stars with σ_ϖ/ϖ < 5% inside 400 pc | 136 (both horns) | |

## 1. Frequency-frame test (complete)

The observed v_helio = -84 ± 1 km/s (Méndez 2025) excludes an HI-line beacon tuned to any shared frame:

| Frame | Exclusion |
|---|---|
| Earth-targeted | 46× tolerance (corrected from 69×; sign fix in commit e891f77, run 48816625049) |
| LSR | 51× |
| Galactic rest | 19× |
| CMB | 168× |

Only the sender's own rest frame survives. Output: `results/gaia_dr4/frame_test.json`. The remaining dependency is the reconstruction of the 1977 2nd-LO frame (open item `new_conflict_11`).

## 2. Velocity × timing on the 213 stars with |RV + 84| < 30 km/s (both horns)

| Membership scheme | Sender-frame tolerance | Reaction window | Expected joint matches |
|---|---|---|---|
| Beam-weighted | ±1.5 km/s (barycentre-corrected) | 1 yr | **0.0024** |
| Beam-weighted | ±1.5 km/s | 10 yr | **0.025**; best single star 0.014 |
| Beam-weighted | ±30 km/s (planet orbit uncorrected) | 10 yr | 0.46; best single star 0.15 |

- Expected RV-only matches (±1.5 km/s, beam-weighted): **2.6**, close to the DR3 chance estimate (about 1.2, scaled up for DR4's larger RV sample).
- **Reading:** no DR4 star with a measured RV satisfies both the sender-frame velocity and synchronisation with a historical Galactic supernova. This is a preliminary null for the strict convention.

## 3. Timing-only near coincidences among precise nearby stars

These stars sit on a supernova ellipsoid close to 1977, but **every one fails the frequency test, or has no RV**:

| Gaia DR4 source_id | Horn | d (pc) | Event | Ellipsoid crossing | Lag before Wow! | Beam weight | RV (km/s) |
|---|---|---|---|---|---|---|---|
| 6765794503164577024 | neg | 92.57 | Tycho | 1970.1 | 7.6 yr | 0.90 | +0.2 ± 2.0 (fails) |
| 6765984508218291712 | pos | 79.24 | Cas A | 1972.1 | 5.5 yr | 0.08 | -8.1 ± 0.3 (fails) |
| 6765739561941966080 | neg | 148.98 | Crab | 1979.6 | -2.0 yr (after) | 0.58 | none (M dwarf, G = 18) |

Notes:
- 6765794503164577024 and 6765794503158886016 (90.85 pc) are probably a wide pair. RUWE is missing for both, so check the astrometric solution type.
- Whether two or three timing-only coincidences per field is unusual can only be judged against the control fields.

## Next

1. Push the branch and run the `gaia-schelling` workflow (Wow! field plus controls).
2. Verify event distances and dates against primary papers; replace `verify` tags.
3. Reconstruct the 1977 Ohio SETI 2nd-LO frame (Dixon & Cole 1977) to close `new_conflict_11`.
4. Add the anomaly layers: IR excess (2MASS/WISE), DR4 exoplanet table join, non-single-star solutions.

---

## Addendum: Wow! field vs 1,000 control fields (GitHub run 48732308914)

All 1,000 control fields completed with 0 errors (median 33,718 stars per field, against 38,399 in the Wow! field). The Wow! field job in that run failed on an astropy 8 API change before querying (fixed: solar velocities are now explicit constants). The comparison below therefore uses the local Wow! summary, which comes from the same code path for these metrics.

Empirical p = fraction of controls whose value is at least the Wow! value:

| Metric | Wow! | Control median | p |
|---|---|---|---|
| Beam: strict joint (±1.5 km/s, 1 yr) | 0.0025 | 0.0007 | 0.24 |
| Beam: relaxed joint (±30 km/s, 10 yr) | 0.47 | 0.44 | 0.46 |
| Beam: ellipsoid timing only (10 yr) | 29.7 | 22.3 | 0.26 |
| Beam: RV only (±1.5 km/s) | 2.63 | 2.92 | 0.58 |
| Méndez tight localisation: strict joint (1 yr) | 0.0013 | 0.00001 | 0.06 |
| Méndez tight localisation: ellipsoid timing only (10 yr) | 5.58 | 3.78 | 0.24 |

**Reading:** the Wow! field is statistically ordinary on every metric. The one low value (p ≈ 0.06, Méndez tight localisation) rests on an absolute expectation of 0.0013 matching stars. It is low only because most control strips contain no RV stars at all. With about 16 metrics tested, it is not significant after the look-elsewhere correction, and no individual star passes both tests. **Preliminary verdict: a clean null for the hydrogen-line Schelling beacon hypothesis at Gaia DR4 depth.** This must be confirmed with the Wow! field rerun on GitHub (astropy 8) and with the event constants verified.

---

## Addendum: supernova constants verified against primary sources (11 Dec 2026)

Dates are first sightings as recorded on Earth, from Green & Stephenson 2003 (arXiv:astro-ph/0301603). They are converted with decimal year = (day of year − 0.5)/365.25. Pre-1582 dates are Julian; the offset of at most 10 days sits inside t_err.

| Event | Date (adopted) | Distance (adopted) | Distance source | Change from draft |
|---|---|---|---|---|
| SN 1006 | AD 1006 Apr 30 → 1006.327 | 2.17 ± 0.08 kpc | Winkler, Gupta & Long 2003, ApJ 585, 324 | 2.18 → 2.17 |
| Crab (SN 1054) | AD 1054 Jul 4 → 1054.505 | 1.90 +0.22/−0.18 kpc | VLBI parallax, Lin et al. 2023 (arXiv:2306.01617); Gaia EDR3 2.08 kpc agrees | 2.0 ± 0.5 → 1.90 |
| SN 1181 / Pa 30 | AD 1181 Aug 6 → 1181.595 | 2.30 +0.12/−0.11 kpc | Gaia EDR3 (Bailer-Jones et al. 2021) for Parker's star, as used by Ritter et al. 2021 | errors refined |
| Tycho (SN 1572) | AD 1572 Nov 6 → 1572.850 | uniform 2.5–4.0 kpc | spans Kozlova & Blinnikov 2018 (2.8 ± 0.4), light echoes (3.2), Hayato et al. 2010 (4 ± 1) | date Nov 11 → Nov 6 (first sighting) |
| Kepler (SN 1604) | AD 1604 Oct 9 → 1604.773 | 5.1 +0.8/−0.7 kpc | Sankrit et al. 2016, ApJ 817, 36; Ruiz-Lapuente 2017: 5.0 ± 0.6 | none |
| Cas A | AD 1671.3 ± 0.9 (knot convergence; no recorded sighting) | 3.4 +0.3/−0.1 kpc | Thorstensen, Fesen & van den Bergh 2001, AJ 122, 297 (date); Reed et al. 1995 (distance) | none |

**Literature alternatives, run as a sensitivity case** (`wow-analyse --events alt`):
- SN 1006 at 1.70 kpc, from revised Hα shock-speed models.
- Cas A in AD 1680, assuming ejecta deceleration and Flamsteed's possible sighting.

**Effect on the Wow! field:**

| Metric | Draft constants | Verified | Alternatives |
|---|---|---|---|
| Beam: strict joint, 1 yr | 0.00247 | 0.00246 | 0.00123 |
| Beam: strict joint, 10 yr | 0.0249 | 0.0247 | 0.0128 |
| Beam: ellipsoid timing only, 10 yr | 29.65 | 29.64 | 29.31 |
| Méndez tight localisation: strict joint, 10 yr | 0.0131 | 0.0129 | 0.0040 |

The verified constants move every metric by less than 1%; the alternatives only lower the joint numbers. **The null is robust to the supernova inputs.**

**Near coincidences under the verified constants:**
- **Tycho:** the 92.57 pc K dwarf in the negative horn (source_id 6765794503164577024; crossing 1970.0; P = 0.93 in the 10-yr window) is unchanged under both constant sets. Its RV of +0.2 km/s fails the sender-frame test.
- **Cas A:** the 79 pc star's coincidence disappears if Cas A dates to 1680.
- **Kepler:** about 20 stars near 850–900 pc reach P ≈ 0.2–0.36. This is broad smearing from the Kepler distance uncertainty, not sharp matches, and none has an RV near −84 km/s.

---

## Final results (GitHub runs 48752411007 for the controls, 48763333431 for the Wow! field and the summary; commit 8d773b6)

- **1977 frame.** The printed 2nd-LO drift (110 kHz/h) is reproduced only by Galactic-standard-of-rest tracking. The fits give rms 0.50 kHz for the IAU 1964 rotation, and a free fit of 265 km/s (258–272) reaches the 1 kHz print quantisation. Barycentric and LSR tracking leave 6.5–7.1 kHz. The fitted software zero point is ≈ 120.0 MHz, matching Méndez et al.'s stated pre-1977-Dec-13 setting. Their 120.1 MHz hardware zero point reproduces −84.4 km/s from the printout; the bare 120.0 MHz gives −105.5 km/s, which is carried as a sensitivity case. This closes `new_conflict_11`: the repository's "LSR" label is wrong.
- **Frame test.** Every shared frame is excluded by at least 19× the tolerance, across all localisations and both velocities.
- **Controls.** 1,000 of 1,000 fields completed, all with anomaly layers, 0 errors.
- **Comparison.** The Wow! field is ordinary on all 48 joint, timing and velocity statistics; the smallest p is 0.06. Anomaly layers:

  | Layer | Wow! | Control median | p |
  |---|---|---|---|
  | Exoplanet candidates | 0 | 0 | 1.00 |
  | Hephaistos pre-selection | 0 | 0.30 | 1.00 |
  | NSS orbits | 32.8 | 33.8 | 0.55 |
  | NSS accelerations | 15.4 | 22.7 | 0.93 |
  | RUWE > 1.4 | 158 | 145 | 0.39 |
  | Variables | 746 | 711 | 0.46 |

- **Paper.** `papers/gaia-schelling/manuscript.pdf` (7 pages) is generated from these artifacts with no hand-typed numbers.

## Sensitivity and coverage (run 48840124268, commit 90b6e06)

- Injection-recovery, 24,000 planted senders (2,000 per event and window), detection threshold = control-field 95th/99th percentile of the largest single-star joint score. Recovered at 5% FAR: 62% (1 yr), 58% (10 yr); at 1% FAR: 46%, 36%. Times Gaia RV completeness at the planted distance: 30% / 27%.
- Per event (10 yr, 5% FAR): SN 1006 28%, Crab 71%, SN 1181 69%, Tycho 81%, Kepler 21%, Cas A 79%. RV completeness at the shells: 20, 15, 7, 76, 24, 100%.
- Main loss: median p_rv of a true sender 0.29 (Gaia RV errors exceed the 1.45 km/s tolerance).
- Ground-based RV surveys (RAVE DR6, APOGEE DR17, GALAH DR3/DR4, Gaia-ESO DR5): 31 entries inside the query boxes, 0 without a Gaia DR4 RV (`papers/gaia-schelling/data/rv_surveys.json`).
- Beam: no measured two-dimensional Big Ear pattern is published; the model follows Méndez et al. 2025 (Gaussian 8' in RA, +/-20' in Dec).

