# Was the Wow! Signal a Hydrogen-Line Beacon? (draft)

AASTeX v7 manuscript for the Gaia DR4 joint Schelling test. Target: International Journal of Astrobiology (preprint on arXiv first).

## Rule: no hand-typed numbers

Every number in `manuscript.tex` is a macro defined in `numbers.tex`, or a row of `tables/*.tex`. `make_numbers.py` generates both from the outputs of the `gaia-schelling` GitHub workflow. To change a number, change the pipeline or its cited inputs in `research/gaia_dr4/config.py`, never the TeX. Values not yet computed print as **PENDING**.

## Rebuild

1. Run the workflow on GitHub (Actions → gaia-schelling → Run workflow), then download its artifacts:
   ```
   gh run download <run-id> --repo zabdax/Research_WoW --name wow-field --dir results/gaia_dr4/final/wow-field
   gh run download <run-id> --repo zabdax/Research_WoW --name summary   --dir results/gaia_dr4/final/summary
   ```
2. Generate the numbers and tables:
   ```
   python papers/gaia-schelling/make_numbers.py --wow-field results/gaia_dr4/final/wow-field --summary results/gaia_dr4/final/summary
   ```
3. Survey cross-match (queries live services; output is committed as `data/rv_surveys.json`):
   ```
   python -m research.gaia_dr4.rv_surveys --stars <wow-field dir>/wow/wow_stars.csv --out papers/gaia-schelling/data
   ```
   The injection-recovery results are read from `<summary dir>/injection/injection.json`.
4. Figures (needs the control-run artifacts `controls-*` as well):
   ```
   python papers/gaia-schelling/make_figures.py --wow-field <wow-field dir> --summary <summary dir> --controls <dir with controls-* artifacts>
   ```
5. Compile:
   ```
   cd papers/gaia-schelling && tectonic -X compile manuscript.tex
   ```

## Before submission (author items)

- Authors: Shaad and Khan, from the paper-rev2 author block (ORCIDs, affiliations, e-mails). Both authors have confirmed (2026-12-11).
- AI-use disclosure: drafted in the acknowledgements; the authors should confirm the wording.
- Gaia DR4 is cited as Gaia Collaboration, Brown, Vallenari et al. 2026, arXiv:2612.06191 (accepted in A&A); add the journal reference once published.
- Zenodo: the paper cites the repository's concept DOI 10.5281/zenodo.23301439 (GitHub integration; v1.0.0 and v1.0.1 exist). A new GitHub release mints the version DOI for this paper; cite it once minted. (paper-rev2 cited 10.5281/zenodo.23301789, which belongs to the separate Research_WoW-open repository.)
- Every reference in `references.bib` was checked against its arXiv or Crossref record on 2026-12-11.
