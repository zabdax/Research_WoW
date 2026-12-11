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
| Earth-targeted | 69× tolerance |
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
