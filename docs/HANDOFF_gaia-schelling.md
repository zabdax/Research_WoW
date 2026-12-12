# Handoff: Gaia DR4 hydrogen-line beacon study of the Wow! signal

Checkpoint written 2026-12-12. Read this first. It covers what exists, where it lives, how it is
produced, which rules the authors insist on, and how to make a revision without breaking anything.

## 1. The paper in one paragraph

*Was the Wow! Signal a Hydrogen-Line Beacon? A Reconstruction of the 1977 Frequency Frame and a Gaia
DR4 SETI Ellipsoid Test*, by Zubayer Hasan Shaad (Government Tolaram College, ORCID 0009-0002-2322-8553)
and S M Shadman Khan (Govt. Sundarban Adarsha College, ORCID 0009-0009-8153-6352). AASTeX 7, 12 pages,
target journal AJ (fallback International Journal of Astrobiology).

1. **Tracking frame.** The 82 printed second-LO values of the event night show that Big Ear tracked a
   Galactic standard of rest; the repository label "LSR" is wrong.
2. **Frequency versions.** Four published versions are rederived from the same printed value. With
   the channel-order inversion of Méndez et al. 2025, every shared rest frame is excluded by ≥18.5
   tolerances. With the original order it is ≥7.3 (Ehman 1998); only the uncorrected Kraus 1994
   value leaves the LSR open (2.7).
3. **Gaia test.** Gaia DR4 kinematics plus SETI Ellipsoid timing against six historical supernovae,
   calibrated on 1,000 control fields, give a null result: primary p = 0.32, family-wise p = 0.34.
   Injection-recovery: 62% (58%) conditional recovery, 31% (26%) after RV completeness.

## 2. Where everything lives

**Repositories**

| Place | Role |
|---|---|
| `F:\Research_WoW!` = github `zabdax/Research_WoW` | Working repository. Was public only so GitHub Actions could run; the owner is making it private again. **Never delete anything here.** |
| `F:\Research_WoW-open` = github `zabdax/Research_WoW-open` | Public reproducibility repository with the Zenodo webhook. Gets only important new work. |

**Zenodo**

- Concept DOI: 10.5281/zenodo.23301789. It belongs to Research_WoW-open.
  (10.5281/zenodo.23301439 belongs to Research_WoW. Do not cite it.)
- Release v2.0.0 of Research_WoW-open (2026-12-12) = **10.5281/zenodo.25120683**, cited in the paper.
- Earlier release v.0.0.1 = 10.5281/zenodo.23301790, the older forensic-bounds paper.

**Key paths** (identical layout in both repositories)

| Path | What |
|---|---|
| `research/gaia_dr4/` | All analysis code (section 4) |
| `tests/test_gaia_dr4.py` | 28 unit tests |
| `.github/workflows/gaia-schelling.yml` | Full analysis on GitHub runners |
| `papers/gaia-schelling/` | Manuscript and generators (section 5) |
| `papers/gaia-schelling/audit/` | Referee-revision records (section 7) |
| `data/gaia_dr4/run_48934591141/` | Open repo only: compressed derived outputs of the run used in the paper |
| `results/gaia_dr4/` | Working repo only, gitignored: local downloads of run artifacts |

The local result folders in the working repo:

- `rev_a24c273/`: the current paper's run. Use `wow-field/`, `summary_v2/` and `controls/`.
- `final_*`, `final/`, `wow*/`: earlier runs, kept for history only.

**Other documents**

- Earlier design and results notes: `docs/design/research-direction-2026-12.md` and
  `docs/results/GAIA_DR4_PRELIMINARY_2026-12-11.md`. They predate the referee revision; the paper
  and its audit folder are authoritative.

## 3. Rules the authors insist on

1. **Commits.** The sole author is zabdax (git user Zubayer Hasan Shaad). Never add Co-Authored-By
   or "Generated with Claude" lines. Commit directly to `main` with no PR, unless asked to use a
   branch (the referee revision used `referee-revision`, then fast-forwarded `main`).
2. **What to commit.** The working tree of Research_WoW holds the owner's own uncommitted folder
   reorganisation. Commit only your own files: `git commit -- <paths>`, and `git add -f` where
   `.gitignore` excludes a path (docs/results, figures, png).
3. **No hand-typed numbers.** Every number in the paper is a LaTeX macro in `numbers.tex`, written
   by `make_numbers.py` from pipeline outputs. Constants must come from cited primary sources in
   `research/gaia_dr4/config.py`; analysis choices are labelled as choices there. Never edit
   `numbers.tex` by hand.
4. **Heavy compute runs on GitHub Actions.** The owner's laptop can't handle it. Local work is
   limited to edits, small checks, tests (about 5 s) and reading result files.
5. **Verify every reference** against Crossref or arXiv before adding it.
6. **Report outcomes honestly.** If a result weakens, say so; the referee revision did.

## 4. The analysis pipeline (`research/gaia_dr4/`)

**Modules**

| Module | Purpose |
|---|---|
| `config.py` | Frozen inputs with sources: signal record, four `VELOCITY_SCENARIOS`, tolerances (1.45 km/s strict, 29.78 orbit-uncorrected), localisations, six supernovae (verified), reaction windows (1, 10 yr), parallax treatments, RV-variable criterion, control-field design. Primary choices: `PRIMARY_VELOCITY="mendez2025"`, `PRIMARY_REACTION_WINDOW_YR=1.0`, `PRIMARY_PARALLAX="dr4_bias"` (fixed before results) |
| `lo_frame.py` | 1977 second-LO reconstruction from the Ohio-SETI `.sav`, fetched from a pinned commit with a SHA-256 check (`ensure_sav`). Provides `fit_all`, `fit_rotation_speed`, `diagnostics` (row 14, robust fit, likelihood interval, convention variants), `wow_velocity`, `frequency_versions` |
| `physics.py` | Frame predictions; `DistancePosterior` (EDSD prior, exact CDF, `ppf`); ellipsoid delay and closed-form inverse; `ellipsoid_match_prob_exact` (one event); `ellipsoid_union_prob` (all six events, one shared stellar distance, exact step-function integral); RV match; minimum EIRP |
| `joint.py` | Per-star probabilities, RV classes, parallax treatments, field summaries |
| `fields.py` | Gaia ADQL (CIRCLE, left join to `all_source_rvs`), membership weights (`loc`, `beam`, `beam_gdec`), deterministic control fields |
| `run.py` | CLI subcommands: `frames`, `wow-query`, `wow-analyse`, `controls`, `summarize` (includes the family-wise min-p calibration), `geometry`, `inject`, `exo-table` |
| `injection.py`, `anomalies.py`, `geometry_checks.py`, `rv_surveys.py`, `tap.py` | Supporting modules |

**Gaia archive practicalities**

- ESA TAP must be used asynchronously. BOX queries get aborted, so the code uses CIRCLE plus a
  local box cut.
- DR4 corrected parallax = `parallax − tentative_parallax_bias`.
- `radial_velocity` already holds the systemic velocity when an orbit solution exists.

**Workflow** (`gaia-schelling.yml`, manual dispatch)

1. The `wow-field` job runs tests, the frame test, queries and analysis.
2. `plan` and 60 `controls` chunks (20 in parallel) process the 1,000 control fields.
3. `summarize` compares the Wow! field with the controls and runs the injections.
4. `controls_run_id` reuses earlier control artifacts, for runs that change only the Wow! field.

A full run takes about 2 hours; the Wow! field alone takes about 25 minutes.

**The run behind the current paper**

- Run 48934591141 at commit a24c273: 999 controls completed. One failed (ctl0325) because the
  archive aborted its query; the paper says so.
- Two steps were recomputed locally on its artifacts, and the README records it:
  - `summary_v2` adds the family-wise calibration; every p-value is identical to CI.
  - `geometry_checks.json` was rerun after a unit fix.

## 5. The paper (`papers/gaia-schelling/`)

**Files**

| File | Role |
|---|---|
| `manuscript.tex` | Source; uses only macros for numbers |
| `numbers.tex`, `tables/*.tex` | Generated: never edit |
| `make_numbers.py` | Writes `numbers.tex` and the tables. Has a `revision_macros()` block and `check_consistency()` assertions. Missing inputs print **PENDING** |
| `make_figures.py` | Draws `figures/lo_fit.pdf`, `controls.pdf`, `rv_distance.pdf` |
| `references.bib` | Every entry verified; `kraus1994` is the NRAO archive manuscript |
| `aasjournalv7.bst` | Patched once, so organisation authors are not cited as "( Gaia Collaboration" |
| `Orcid-ID.png` | Must stay next to the manuscript: AASTeX draws the ORCID icon from it |
| `unpack_run.py` | Open repo: restores the archived outputs to `results/gaia_dr4/run_48934591141/` |
| `README.md` | Build commands, layout notes, Zenodo notes |

**Rebuild** (light; from the repository root)

In the working repo the inputs are `results/gaia_dr4/rev_a24c273/{wow-field,summary_v2,controls}`.
In the open repo, run `unpack_run.py` first and use `results/gaia_dr4/run_48934591141/...`.

```
python papers/gaia-schelling/make_numbers.py --wow-field <wf> --summary <summary>
python papers/gaia-schelling/make_figures.py --wow-field <wf> --summary <summary> --controls <controls>
cd papers/gaia-schelling && tectonic -X compile manuscript.tex
```

**Checks after every build**

- 0 occurrences of "PENDING" and "??" in the PDF text.
- No "Undefined control sequence" in the tectonic output.
- Look at the pages: render them with PyMuPDF (`fitz`) and inspect them.

## 6. Revision history (main branch of Research_WoW)

- **b5bc923 … 8f8a020.** Pipeline built and parallelised; astropy-8 fix; supernova constants
  verified; LO frame reconstruction and anomaly layers; first manuscript with generated numbers.
- **e891f77.** Sign error in the Earth-targeted frame fixed (46× rather than 69×).
- **97d110b … a6fa32e.** Authors, prose, figures, injection-recovery, survey RV check, DR4 and
  Zenodo citations.
- **a24c273 … 63dcd59** (referee revision, from two reviews):
  - exact shared-distance six-event union, with independent event seeds;
  - DR4 parallax bias;
  - RV classes (Katz et al. 2023 criterion);
  - Ehman and Kraus velocity scenarios;
  - Gaussian-declination beam variant;
  - longitude-matched control subsets;
  - family-wise min-p calibration;
  - LO diagnostics, including a likelihood interval for the rotation speed;
  - geometry checks;
  - Hobart date error fixed.
- **5094bb5.** ORCID icons, Ehman and Kraus citations, bibliography volumes, citation-spacing fix,
  layout.
- **49aa27b.** Data availability points to Research_WoW-open and its DOIs.

In Research_WoW-open: c8b8ecc (study added), release v2.0.0, then 1e8e1b7 (DOI cited).

## 7. Audit records (`papers/gaia-schelling/audit/`)

- `REVIEW_RESPONSE.md`: verdict and action for every referee point (correct, partly correct, not
  confirmed).
- `METHODOLOGICAL_CHANGES.md`: each code change, the reason for it and how it was validated.
- `BASELINE_VS_REVISED_numbers.md`: generated by `diff_numbers.py` from `baseline_numbers.tex`
  (main at fb9ddd5) and the current `numbers.tex`.

## 8. Known limitations and open items

**Not testable with public data**

- **Channel order.** The inversion can't be verified without other nights of the restricted
  40,000-event Ohio SETI archive.
- **Zero point.** The 0.1 MHz oscillator correction can't be checked from the printout either.
- **Rotation speed.** It is degenerate with the solar-motion term: 265 km/s with solar motion,
  246 km/s without it.

**Limits of the test itself**

- The sensitivity depends on Gaia radial velocities, which exist for only 4.3% of the
  beam-weighted sources. Coverage is poor on the Crab, SN 1181, SN 1006 and Kepler shells.
- No measured two-dimensional Big Ear beam pattern has been published.
- Two stars pass only the loose orbit-uncorrected condition. They are named in Results as
  follow-up targets: 6765794503164577024 (Tycho ellipsoid, 93 pc) and 6765794709322804480
  (870 pc, −78.7 km/s).

**Before submission**

- Final read-through by both authors.
- Both authors have already confirmed authorship, and the AI-use statement is in the
  acknowledgements.

## 9. How to make common revisions

- **Text-only change.**
  1. Edit `manuscript.tex`.
  2. Recompile.
  3. Commit to Research_WoW `main`.
  4. If the change matters publicly, copy the paper folder to Research_WoW-open (section 10).
- **New or changed number.**
  1. Add a macro in `make_numbers.py`, read from a pipeline output.
  2. Regenerate.
  3. Use the macro in the text.
- **Analysis change.**
  1. Change the code under `research/gaia_dr4/` and add a test.
  2. Run the tests locally (about 5 s).
  3. Commit and push, so the workflow sees the code.
  4. Dispatch the workflow on GitHub:
     `gh workflow run gaia-schelling.yml --ref main` (add `-f run_controls=false
     -f controls_run_id=<id>` if the controls are unaffected).
  5. Download the artifacts. The network is slow, so use `curl -C -` with resume, or HTTP range
     requests for single files.
  6. Regenerate numbers and figures, then rerun `diff_numbers.py` for the record.
  7. If Research_WoW is private by then, run the workflow in Research_WoW-open instead.
- **New reference.** Verify it on Crossref or arXiv, add it to `references.bib`, cite it.

## 10. Updating the public archive and minting a new Zenodo version

1. Copy the changed paths from `F:\Research_WoW!` to `F:\Research_WoW-open` (same layout).
2. If the run changed, refresh `data/gaia_dr4/run_<id>/` as in `unpack_run.py`:
   - gzip `wow_stars.csv` and `injections.csv`;
   - concatenate all `controls_chunk*.jsonl` into `controls_all.jsonl.gz`;
   - update the run id in the scripts and READMEs.
3. Check reproduction in the open repo:
   - run `unpack_run.py`, then `make_numbers.py`;
   - `numbers.tex` must be identical;
   - run the tests.
4. Bump `version` in `.zenodo.json` and `CITATION.cff`, and update the README.
5. Scan for secrets, home address and phone number before pushing.
6. Commit and push to `main`, then: `gh release create vX.Y.Z -R zabdax/Research_WoW-open --target main`.
   Releasing needs the owner's explicit go-ahead: it is public and the DOI is permanent.
7. Zenodo mints the version DOI within about a minute. Find it with:
   `https://zenodo.org/api/records?q=conceptrecid:23301789&all_versions=true&sort=mostrecent`
8. Put that DOI in `\VersionDOI` in `manuscript.tex`, in both repositories.

## 11. Environment gotchas (Windows laptop)

- **Astropy downloads.** They can hang. Before local tests set
  `iers.conf.auto_download=False; iers.conf.auto_max_age=None`.
- **Long scripts.** Shell commands that are too long fail on Windows: write a script file and run it.
- **Paths in Python.** In Git Bash, pass `/f/...` paths as arguments; inside Python code use `F:/...`.
- **Slow artifact downloads.** `gh run download` can stall: use `curl -C -` against the artifact's
  redirect URL.
- **LaTeX build.** `tectonic -X compile manuscript.tex`. The "Fontconfig error" line it prints is
  harmless.
