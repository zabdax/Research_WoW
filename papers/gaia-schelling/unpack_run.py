"""Unpack the archived outputs of GitHub Actions run 48934591141 into the layout the paper scripts read.

  python papers/gaia-schelling/unpack_run.py

Source: data/gaia_dr4/run_48934591141/ (compressed, derived outputs only; the raw Gaia query
tables are not archived because the workflow re-queries them). Writes results/gaia_dr4/run_48934591141/:
  wow-field/   frame_test.json, environment.txt, exoplanet_candidates.csv, wow/, wow_alt_events/
  summary/     summary_vs_controls.json, injection/
  controls/    controls_chunk000.jsonl (all 1000 control-field records)
Then:
  python papers/gaia-schelling/make_numbers.py --wow-field results/gaia_dr4/run_48934591141/wow-field \
      --summary results/gaia_dr4/run_48934591141/summary
  python papers/gaia-schelling/make_figures.py --wow-field results/gaia_dr4/run_48934591141/wow-field \
      --summary results/gaia_dr4/run_48934591141/summary --controls results/gaia_dr4/run_48934591141/controls
"""
import gzip
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "data" / "gaia_dr4" / "run_48934591141"
DST = ROOT / "results" / "gaia_dr4" / "run_48934591141"


def main():
    for f in SRC.rglob("*"):
        if f.is_dir():
            continue
        rel = f.relative_to(SRC)
        if f.name == "controls_all.jsonl.gz":
            out = DST / "controls" / "controls_chunk000.jsonl"
        elif f.suffix == ".gz":
            out = DST / rel.with_suffix("")
        else:
            out = DST / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        if f.suffix == ".gz":
            with gzip.open(f, "rb") as a, open(out, "wb") as b:
                shutil.copyfileobj(a, b)
        else:
            shutil.copyfile(f, out)
        print("wrote", out.relative_to(ROOT))


if __name__ == "__main__":
    main()
