# Project status and route to publication (11 December 2026)

Written after a full pass over the repository: README, AGENT_BRAIN_v2, PRD, `docs/`, `audit/`, `publication/IJA/`, `paper_rebuild_2026-11/`, the research vault (166 notes) and the completed hyperresearch run `wow-paper-audit-9e22e6` (25 Nov 2026).

## 1. What has been done

| Era | Dates | What happened | Outcome |
|---|---|---|---|
| 1. Heuristic prototype | to mid-2026 | Five-way Bayesian score over H1 to H5 | Abandoned. It produced about 75% for H3 from point estimates and made-up selection functions. Frozen under `legacy/` and the tag `phase2-prototype-audit` |
| 2. Provenance framework | mid-2026 | Evidence and inference kept apart; YAML evidence vectors with provenance classes; 112 pytest guardrails | Works. The five-way posterior is switched off (`confirmatory_comparison_enabled: false`) |
| 3. Forensics | Aug to Sep 2026 | Arecibo Wow! II vector frozen (1420.726 MHz, at least 256 ± 63 Jy, Table 4 latitude typo found); Hobart archive taken in (5.8 GB, 81,913 spectra, 1998/99 plus 2010 to 2014); Gray & Ellingsen 2002 reconciled; Horizons comet geometry | Solid evidence base. The 2010 to 2014 thresholds and candidate lists are with Bob Gray, who has not been contacted |
| 4. IJA manuscript | Oct 2026 | "The Wow! Signal: Exploring the Boundaries of Evidence and Inference", 16 pp (`The_Wow__Signal__4_.pdf`) | Independent audit on 6 Nov said **NOT READY**. The H5 Hobart ratio of 0.65 is a truncation artifact (0.119 under the exact sum). The text says a 162 s horn gap but the code uses 172.37 s. The Zenodo DOI could not be resolved. The HI4PI `f_ch` factor has no derivation |
| 5. Revisions | 16 to 19 Nov 2026 | IJA Overleaf packages with a rewritten H5 section and an exact Poisson coverage model | Partly fixed |
| 6. Hyperresearch audit | 25 Nov 2026 | 16-step run, 112 sources; AASTeX rebuild in `paper_rebuild_2026-11/` (about 4,750 words, 3 figures) | Verdict: **Q2 is reachable, Q1 is not yet in reach.** Six required fixes were applied in the rebuild |

## 2. Why the work keeps stalling

1. **The paper has no quantitative result of its own.** Each headline is one of three things: someone else's number (the Kipping and Gray maxima, now relabelled as "attributed, not reproduced"), a bound that depends on how the flux is calibrated, or a refusal ("we cannot compute this"). A careful audit of other people's work is publishable, but it reads as a Q2 or IJA paper. Referees in Q1 journals expect a new measurement or a validated method.
2. **The project audits itself over and over instead of producing new results.** Since October, each cycle has been another audit of the same manuscript: the 6 Nov review, the 16 and 19 Nov packages, then the 25 Nov hyperresearch run. None of them added new data or a new calculation.
3. **External blockers were never chased.** No email has gone to Bob Gray (drafts are in `docs/acquisition/bob_gray_*`). No one has asked Simon Ellingsen for permission to publish derived Hobart results.
4. **The repository is in an inconsistent state.** A large reorganisation (renames and moves) is staged but not committed, and many files are untracked: `audit/`, `publication/`, `paper_rebuild_2026-11/`, `research/`. There are three competing "current" manuscripts: `papers/main/`, `publication/IJA/overleaf_upload_2026-11-19/` and `paper_rebuild_2026-11/`.

## 3. Things that changed the picture

- **Competing preprint.** von Liechtenstein, Zenodo 10.5281/zenodo.23707237 (27 Oct 2026), transcribes the whole 15 to 16 August 1977 Big Ear run (5,974 records). It also searches 12 nearby dates for a recurrence and runs injection-recovery tests. This removes "re-reduction of the printouts" as a novelty claim, and the paper must cite it.
- **Arecibo Wow! II is still an arXiv preprint (2508.10057v1).** The September 2026 PHL page reports more than 300 Jy and revised right ascensions, but there is no journal version and the raw data are restricted.
- **I checked the Kipping & Gray estimator defect directly against `data/kipping_master_dl/wow-main/wow.f90`.** It is real:
  - Cells with `ln L > -3.0574 - 1.2725 ln T` skip the Monte Carlo step and get `n=11, sumcounts=11000` hard-coded (p ≈ 0.001).
  - The loops run `k1=1..150` and `k2=1..160`, but the grid step is divided by `kmax-1 = 99`. The grid therefore runs past the stated `Tmax` and `Lmax`, up to about 8 d and about 280 per day. That matches the "280.4 per day" in their Eq. 8.
  - `random_seed()` is called before every draw.
  - The waiting-count estimator `p = n/sumcounts` counts the successful trial as a failure. This biases the result low by about 27% at the published peak.

  The 25 Nov audit found these defects. They are what can lift this work above Q2.

## 4. Recommended main work: a paper with its own quantitative result

**Working title:** *An exact likelihood for repeating-source models of the Wow! signal, with constraints from the Hobart follow-up archive.* Targets: MNRAS or AJ (Q1).

| Part | Content | Status / dependency |
|---|---|---|
| A. Reproduce the published estimator | Rebuild all 25,600 cells with an archived compiler and seed. Report how far the result can be regenerated: the hard-coded region, the waiting-count bias, the grid overrun | Fully in our hands. The code exists in `audit/h5_final_validation/` and `research/h5_revised/` |
| B. Exact likelihood | The exact stationary Poisson coverage model (already derived and cross-checked to 1e-12). Posteriors and credible intervals for T and λ under stated priors, with prior and boundary sensitivity. Compare with the published 32.3%, 3.27% and 1.78% | Largely done. Needs write-up plus the prior-domain study |
| C. Explicit Hobart observation operator | Model the 1998/99 null as exp[-λ η̄(T) D_W(T)] with injection-recovery η̄, instead of assuming perfect recognition | Needs injection tests run on the 1998/99 ACF products, or a stated recovery model |
| D. New measurement (optional but strongest) | Re-reduce the 81,913 spectra from 2010 to 2014 as a **new** search with a documented threshold and injection-recovery, which gives a measured non-detection limit | Needs Ellingsen's permission to publish derived results. Bob Gray's records would help but are not required, because this would be a new search and not a reconstruction of the old one |
| E. Context (short) | Provenance freeze, comet geometry, H3 brightness-temperature and coherence objections, the identifiability argument, all condensed from the current manuscript | Done; needs condensing |

Fallback: the current `paper_rebuild_2026-11` audit paper can still go to IJA (Q2) once the remaining items in `audit/08_author_approval_items.md` are settled. Do not send both papers with overlapping H5 content. Choose one or split them cleanly.

**Courtesy and risk.** Before publishing a defect in someone else's code, write to David Kipping with the specific findings. The cell-level diagnostics should go in a reproducible supplement.

## 5. Immediate actions (in order)

1. Commit the pending reorganisation and choose one canonical manuscript folder.
2. Decide on the main-paper direction in section 4. This is an author decision.
3. Run a focused hyperresearch session on that direction: likelihoods for repeating sources, injection-recovery in narrowband SETI, Hobart 26 m system and RPFITS details, and the competing preprint.
4. Send the Ellingsen permission request and the Bob Gray request. The drafts already exist.
5. Run Part A (grid regeneration) and Part B (prior study) as code, with tests.
