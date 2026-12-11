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
3. Figures (needs the control-run artifacts `controls-*` as well):
   ```
   python papers/gaia-schelling/make_figures.py --wow-field <wow-field dir> --summary <summary dir> --controls <dir with controls-* artifacts>
   ```
4. Compile:
   ```
   cd papers/gaia-schelling && tectonic -X compile manuscript.tex
   ```

## Before submission (author items)

- Authors: filled from the paper-rev2 author block (Shaad, Khan; ORCIDs, affiliations, e-mails). Confirm both authors approve this paper.
- AI-use disclosure: drafted in the acknowledgements; the authors should confirm the wording.
- Replace the `gaiadr4` placeholder citation with the DR4 summary paper once it has a reference.
- Mint a Zenodo DOI for the tagged repository release and cite it in the Data availability section.
- Every reference in `references.bib` was checked against its arXiv or Crossref record on 2026-12-11.
