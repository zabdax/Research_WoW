# Research direction to break the stall (11 December 2026)

Target: a Q2 journal (International Journal of Astrobiology first; the Astronomical Journal is a stretch). Constraint: heavy computation runs in GitHub Actions, not on the local laptop.

## 1. Why the current paper is stuck, in one sentence

The current manuscript is an audit of other people's numbers. Every headline is borrowed, conditional, or a statement that something cannot be computed. Its best upgrades depend on people (Bob Gray, Simon Ellingsen, David Kipping) or on restricted data (the Ohio SETI reconstruction is limited to the project team; see phl.upr.edu/wow/data, Sep 2026). A paper whose result depends on other people's replies will keep stalling.

**Fix:** build the paper around a new, self-contained measurement made with public data released this month.

## 2. What changed in the outside world

| Item | Status (checked 11 Dec 2026) | Usable now? |
|---|---|---|
| **Gaia DR4** | Released early Dec 2026. TAP tables are live (`gaiadr4.gaia_source`, `gaiadr4.gaia_exoplanet_candidates`, epoch astrometry, `bh_two_body_orbit`, ...). Sync queries currently time out, probably from release-week load, so async queries are needed | **Yes** |
| **Nancy Grace Roman** | Launched 30 Aug 2026; first images expected early 2027; no public science data yet. The Wow! field (l about 12°, b about -19°) is outside the Galactic Bulge Time Domain Survey | **No.** At most a future-work sentence |
| Arecibo Wow! II (Méndez et al. 2025) | Still an arXiv preprint. The PHL page (Sep 2026) gives RA 19h25m26s / 19h28m18s ± 5 s and > 300 Jy | Use as versioned positions |
| Méndez, Dixon & Childers 2026, arXiv:2606.11102 (IAU S404) | Ohio SETI history; mentions more than 40,000 transient events in the archive, mostly unexplored | Cite. The data are restricted |
| von Liechtenstein 2026, Zenodo 10.5281/zenodo.23707237 | Full transcription of the 1977 run, weak-feature ranking, recurrence search, injection tests | Cite. Removes "printout re-reduction" as our novelty |
| McCann 2026, Cambridge Open Engage 10.33774/coe-2026-8sv7w | Lists asteroids in the Ehman and Méndez fields (not peer reviewed) | Can test with our Horizons tooling. Low priority |

## 3. Candidate directions, ranked

| # | Direction | Novel? | Light compute? | Depends on others? | Verdict |
|---|---|---|---|---|---|
| **A** | **Gaia DR4 census of the revised Wow! localisation + SETI Ellipsoid test + transmitter-energetics map** | Yes. Caballero 2022 used EDR3 and the older Ehman positions; nobody has applied the SETI Ellipsoid to the Wow! | Yes (async TAP plus simple maths; Actions-friendly) | No | **Main paper** |
| B | Exact repeater likelihood + full Kipping–Gray grid regeneration | Partly (a methods and correction result) | Grid needs Actions (25,600 cells) | Courtesy contact with Kipping | Companion short paper (RNAAS or MNRAS Letter) or appendix |
| C | Re-reduce the 2010–2014 Hobart spectra as a new search | Yes | Medium | Ellingsen's permission to publish | Later, once permission arrives |
| D | Empirical H1 rate from the Ohio SETI 40,000-event archive | Very novel | Medium | Restricted data | Only via a collaboration with PHL |
| E | Asteroid hypothesis test | Low | Light | No | One paragraph inside A at most |
| F | Polish the current audit paper alone | No | none | Author decisions | Fallback only |

## 4. The recommended paper (Direction A)

**Working title:** *Where could the Wow! signal have come from? A Gaia DR4 census, transmitter-power map and SETI Ellipsoid test of the revised localisation.*

### 4.1 The three results

**R1. Stellar census of both horn fields under three versioned localisations.** The localisations are Ehman 2017, Méndez 2025 (frozen) and PHL Sep 2026. For each, the census covers:
- Gaia DR4 sources inside the Big Ear response, weighted by the beam (about 8′ in RA by 40′ in Dec), with completeness modelled the way Wlodarczyk-Sroka et al. 2020 (MNRAS 498, 5720) did.
- Distances, astrophysical parameters, multiplicity, DR4 astrometric planet candidates, and white dwarfs.
- A reassessment of Caballero's star 2MASS 19281982-2640123 against the revised boxes.

This is the project's existing strength (evidence versioning) applied to a new dataset.

**R2. Transmitter-power map.** For every star, the minimum isotropic-equivalent power (EIRP) needed for a peak flux of at least 256 Jy (frozen) or more than 300 Jy (PHL), over the 10 kHz channel:

EIRP ≥ 4π d² S Δν.

The result is a distribution over the field, compared with Benford cost-optimised beacons and the Wlodarczyk-Sroka and Breakthrough Listen limits. This turns the vague H4/H5 hypotheses into a concrete statement: "if artificial and stellar-hosted, the transmitter must exceed X W for N% of hosts."

**R3. SETI Ellipsoid test (the headline novelty).** This uses the method of Davenport et al. 2022 (AJ; arXiv:2206.04092) and Nilipour et al. 2023 (AJ). A star whose transmitter is synchronised to a conspicuous event lies on that event's ellipsoid at the epoch the signal arrives at Earth. Feasibility was computed today (`scratchpad ellipsoid.py`; it will move into the repo). A star in either horn field would sit on the ellipsoid in Aug 1977 at:

| Event (year seen at Earth) | Separation from the Wow! field | Distance shell in 1977 |
|---|---|---|
| Cas A (~1680) | 99° | 78 pc |
| Tycho (1572) | 108° | 94 pc |
| Crab (1054) | 154° | 148 pc |
| SN 1181 / Pa 30 | 112° | 174 pc |
| SN 1006 | 55° | 541–570 pc |
| Kepler (1604) | 27° | 847–934 pc |

The spread in each shell comes from the SN distance uncertainty. At 78–174 pc, DR4 parallaxes pin the crossing time to around a year or better, so the test is sharp. Deliverables:
- the list of field stars whose distance posterior intersects each shell;
- the crossing epoch with its uncertainty;
- the expected chance-coincidence count from a Galactic stellar density model (Besançon or a Gaia mock), so a positive or a null result carries a calibrated significance.

Either outcome is publishable. A null is a clean exclusion of one well-defined class of synchronisation strategy. A hit becomes a specific follow-up target.

**R4 (short). Follow-up target list.** Stars ranked for MeerKAT, ATA, FAST or GBT, and a statement of what each future non-detection would exclude. This gives observers a reason to cite the paper.

### 4.2 How the existing project material is reused

- The evidence freeze and provenance classes: positions, flux and frequency come from `research/data/mendez_evidence_vector.yaml`.
- The comet and Horizons machinery is reused for the asteroid paragraph (Direction E).
- The H3 brightness-temperature and coherence objections, the identifiability argument and the H5 conditional results are condensed into a short context section. This keeps the audit's honesty without letting it be the headline.

### 4.3 Why this clears Q2 review

- **New data:** Gaia DR4 is three weeks old.
- **A published, peer-reviewed method** (SETI Ellipsoid, AJ 2022/2023) applied to the most famous SETI candidate for the first time. Referees can check the method against a known standard.
- **Quantitative, falsifiable outputs** with chance-coincidence calibration.
- **Fully reproducible from public data**, with no dependence on restricted archives or replies from other people.
- **A precedent in the target journal:** Caballero 2022 (IJA) published a weaker version of R1.

**Risk.** Another group may run a quick DR4 census of the Wow! field. Speed matters: aim for an arXiv posting within roughly 6–8 weeks.

## 5. Compute plan (GitHub Actions)

| Job | Runner work | Output |
|---|---|---|
| `gaia-census` | Async TAP queries to `gaiadr4.gaia_source` and the joins (exoplanet candidates, AP tables) for 2 horns × 3 localisations, with an RA margin for the beam | `data/gaia_dr4/*.parquet` with query text and timestamps recorded (provenance) |
| `ellipsoid` | Monte Carlo over parallax and SN-distance posteriors → crossing epochs; chance-coincidence from a mock catalogue | `results/ellipsoid/*.json`, figures |
| `eirp-map` | Per-star EIRP under 256 Jy and 300 Jy scenarios | table + figure |
| `kg-grid` (Direction B, optional) | Matrix of about 50 jobs × 512 cells of `wow.f90` with fixed compiler and seed | regenerated grid + audit report |

None of this needs the laptop beyond editing. The existing workflow YAMLs in `audit/h5_final_validation/` are the starting template.

## 6. Order of work

1. Commit the pending repo reorganisation and make `paper_rebuild_2026-11/` the single canonical audit manuscript (frozen as the fallback).
2. Create `research/gaia_dr4/`: a query module, an ellipsoid module and tests (tolerances, unit checks against Davenport's SN 1987A numbers).
3. Add a GitHub Actions workflow for the async Gaia queries; first run on the Méndez 2025 frozen boxes.
4. Compute R1–R3 and the chance-coincidence calibration.
5. Draft the AASTeX paper and fold in the condensed audit material.
6. Run a hyperresearch pass on the draft (citations and critics) before arXiv.

## 7. Sources consulted in this pass

- Gaia DR4 release and contents: cosmos.esa.int/web/gaia/dr4; live TAP table list at gea.esac.esa.int (checked 11 Dec 2026)
- Roman launch and data timeline: science.nasa.gov/blogs/roman/2026/08/30/nasas-roman-space-telescope-launches/ ; NASA "9 things" page (first images early 2027)
- Davenport et al. 2022, arXiv:2206.04092 (vault note `draft-version-june-10-2022`); Nilipour et al. 2023, AJ
- Wlodarczyk-Sroka, Garrett & Siemion 2020, MNRAS 498, 5720, arXiv:2006.09756 (vault note `mnras-000-110-2020`)
- Méndez, Dixon & Childers 2026, arXiv:2606.11102 (vault note `advancing-the-search-for-technosignatures`)
- McCann 2026, 10.33774/coe-2026-8sv7w (vault note `asteroids-in-the-fields-of-view-...`)
- PHL Arecibo Wow! data page, phl.upr.edu/wow/data (Sep 2026)
- Caballero 2022, IJA 21(3), 10.1017/S1473550422000015

---

# 8. Upgrade: Direction A+ "A joint Schelling-point test of the Wow! signal" (deep dive, 11 Dec 2026)

Direction A asked *which stars are in the beam*. A+ asks a sharper question: **if the Wow! was a deliberate hydrogen-line beacon, which transmission strategies are still allowed, and does any real star satisfy all of them at once?** A deliberate sender has to make three independent choices, and the record constrains each one:

| Choice the sender makes | What the record fixes | Data |
|---|---|---|
| **Frequency frame:** "transmit at the HI line in frame F" | Observed 1420.726 ± 0.005 MHz ⇒ v_helio = -84 ± 1 km/s (Méndez 2025 Table 4) | Méndez vector + our frame code |
| **Timing:** "transmit when we see conspicuous event E" (SETI Ellipsoid) | Arrival 1977-08-16 03:16 UTC | Historical SN/nova positions and distances + Gaia DR4 parallaxes |
| **Power and host:** "a transmitter on a real star" | Flux ≥ 256 Jy (frozen) / > 300 Jy (PHL) in 10 kHz | Gaia DR4 distances, astrophysical parameters, exoplanet table; 2MASS/WISE for IR excess |

## 8.1 First result, already computed (`research/gaia_dr4/frame_test.py`)

If the sender emitted exactly at the HI rest frequency in a frame shared by everyone (one any civilisation could pick without knowing about us), the signal would arrive at a predictable velocity. The observed velocity is far from all of them:

| Convention | Predicted v_helio | Observed − predicted | Tolerance multiples |
|---|---|---|---|
| Earth-targeted (pre-corrected to our topocentric frame) | -16.9 km/s | -67 km/s | 46× |
| Local Standard of Rest | -10.3 km/s | -74 km/s | 51× |
| Galactic rest frame | -56.3 km/s | -28 km/s | 19× |
| CMB rest frame (Planck dipole) | +159.5 km/s | -244 km/s | 168× |
| **Sender's own rest frame** | anything | ⇒ host RV must be **-84 ± 1.5 km/s** | only surviving convention |

Cross-check: the code reproduces Méndez's LSR value (-73.7 vs their -74 km/s).

*Correction (2026-12-11, commit e891f77): the Earth-targeted row first had the wrong sign (+16.9 km/s, 69×). The prediction equals the barycentric correction, -16.9 km/s; the conclusion is unchanged.*

**A twist that comes straight from our own provenance work.** Ohio SETI itself tuned its search to the Galactic Standard of Rest, on the assumption that a beacon would sit at the HI line in that frame. Across the three published frequency versions, the offset in the reporting frame is:

| Version | Offset in the reporting frame |
|---|---|
| Kraus 1994 | +10.6 km/s |
| Ehman 1997 | -10.6 km/s |
| Méndez 2025 | **-67.6 km/s** |

Under the old values the Wow! looked like exactly what Big Ear was built to find. Under the 2025 revision it does not. *The frequency revision quietly removed the Wow!'s best argument for being a classic hydrogen-line beacon.* This is a versioned sensitivity result, and versioned sensitivity is this project's specialty.

**What must be done before this can be published.** The frame of each reported frequency has to be reconstructed properly. This is the open item `new_conflict_11` in `mendez_evidence_vector.yaml` (the repository README says "LSR" while the paper says "GSR"). The work is to rebuild the 1977 second-LO correction algorithm (Dixon & Cole 1977; the Ohio SETI "first decade" IAU paper) and propagate the uncertainty in the 1977 rotation constant (about ±25 km/s, per Ohio SETI's own description). The frame verdicts for LSR, CMB and the Earth-targeted case are robust to this (they sit 51–168× away). The Galactic-rest verdict (19×) is the one that depends on it.

## 8.2 Joint filter with a calibrated false-alarm rate

- **Velocity alone is not decisive.** A Gaia DR3 control sample (33,855 RV stars within 3°, saved as `research/gaia_dr4/dr3_rv_control_3deg.csv`) gives a median RV of -6 km/s and a robust spread of 46 km/s. About 0.56% of stars fall in the -84 ± 1.5 km/s window. That means about **1.2 chance matches expected in the two horn beams** (about 106 RV stars per horn in DR3; DR4 will have more).
- **Timing alone is not decisive** either, at the far ellipsoid shells (SN 1006 at about 550 pc, Kepler at about 900 pc).
- **Combined, the chance rate collapses.** The joint false-alarm probability is roughly the product of the two rates. We measure it empirically by running the identical pipeline on **about 1,000 control fields** at the same Galactic latitude, avoiding the Wow! field. This look-elsewhere calibration is what makes any hit defensible and any null a clean exclusion.
- **Extra layers, each also run on the controls:**
  - Gaia DR4 astrometric exoplanet or companion candidates;
  - infrared excess (the Project Hephaistos method, Suazo et al. 2024, MNRAS 531, 695, with the 2026 contamination diagnostics);
  - host plausibility (main sequence, age and metallicity; a -84 km/s star is likely an old thick-disk star, which is itself an astrobiology talking point).

## 8.3 Possible outcomes, honestly

| Outcome | Rough odds | What the paper says |
|---|---|---|
| **No star passes velocity and timing** | Most likely | "Under the hydrogen-line Schelling hypothesis, a sender in the Wow! beams is excluded for every universal frame and for ellipsoid synchronisation with all six historical Galactic SNe, to Gaia DR4 depth." A clean, quotable, falsifiable result |
| **One or two stars pass both, consistent with the control-field rate** | Plausible | A ranked follow-up list with stated false-alarm probabilities, which gives observers a reason to point telescopes. Still a strong result |
| **A star passes all layers, and control fields rarely produce such a star** | Unlikely, but this is the "spicy" case | A specific, testable sender candidate with a computed significance. It would need the most careful wording in the paper, and immediate follow-up proposals |
| **Frame reconstruction changes the frozen velocity** | Possible | The frame table is re-run under each convention, and the robust rows (LSR, CMB, Earth-targeted) still stand |

What the paper never claims: that the Wow! was artificial. Every statement is conditional on the stated beacon hypothesis, which fits the identifiability framework already built.

## 8.4 Paper structure (IJA; AJ if the joint test is clean)

1. The record and its versions (frozen vector, three localisations, three frequencies).
2. **The frequency-frame test** (new; mostly analytic, no heavy computation).
3. Gaia DR4 census and EIRP map.
4. SETI Ellipsoid test against six historical SNe (plus bright historical novae as an extension).
5. Joint filter, control-field false-alarm calibration, anomaly layers.
6. Short context: H1–H3 bounds, comets, asteroids, identifiability (condensed from the audit paper).
7. Follow-up target list and what each non-detection would exclude.

## 8.5 Revised compute plan (GitHub Actions)

`gaia-fields` (async TAP, Wow! field + 1,000 control fields) → `frame-and-ellipsoid` (Monte Carlo over parallax, RV and SN distance) → `anomaly-layers` (2MASS/AllWISE/CatWISE crossmatch) → `summary` (false-alarm tables, figures). Each job is light; they run in parallel as a matrix. The async query pattern was tested today and works; synchronous queries time out.
