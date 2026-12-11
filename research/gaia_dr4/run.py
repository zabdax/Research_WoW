"""Command-line entry points (used locally and by .github/workflows/gaia-schelling.yml).

  python -m research.gaia_dr4.run frames      --out results/gaia_dr4
  python -m research.gaia_dr4.run wow-query   --out results/gaia_dr4/wow
  python -m research.gaia_dr4.run wow-analyse --in results/gaia_dr4/wow --out results/gaia_dr4/wow
  python -m research.gaia_dr4.run controls    --chunk 0 --nchunks 20 --out results/gaia_dr4/controls
  python -m research.gaia_dr4.run summarize   --wow results/gaia_dr4/wow --controls results/gaia_dr4/controls --out results/gaia_dr4
"""
from __future__ import annotations

import argparse
import glob
import json
from pathlib import Path

import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

import numpy as np

from . import config as C
from . import fields as F
from . import joint as J
from . import physics as P
from .tap import run_query


def load_box(path, centre):
    """Load a circle query and keep the RA/Dec box it circumscribes."""
    t = J.load_csv(path)
    return t[F.in_box(t["ra"], t["dec"], centre)]


def cmd_frames(a):
    out = {}
    for ver in C.LOCALISATIONS:
        for horn, c in F.horn_centres(ver).items():
            out[f"{ver}_{horn}"] = {"l": c.galactic.l.deg, "b": c.galactic.b.deg, "rows": P.frame_table(c)}
    J.write_json(out, Path(a.out) / "frame_test.json")
    for r in out[f"{C.PRIMARY_LOCALISATION}_pos"]["rows"]:
        print(f"{r['frame']:30s} v_pred={r['v_pred_kms']:+8.1f}  obs-pred={r['obs_minus_pred_kms']:+7.1f}  x{r['tolerance_multiples']:.1f}")


def cmd_wow_query(a):
    with ThreadPoolExecutor(max_workers=2) as ex:  # both horns at once
        futs = {ex.submit(run_query, F.box_adql(c), Path(a.out) / f"wow_{horn}.csv"): horn
                for horn, c in F.query_centres().items()}
        for fu in as_completed(futs):
            fu.result()
            print("saved", futs[fu])


def wow_schemes():
    schemes = {}
    for ver, v in C.LOCALISATIONS.items():
        cs = F.horn_centres(ver)
        schemes[f"{ver}_loc"] = {h: (cs[h], "loc", v["ra_err_s"]) for h in cs}
    cs = F.horn_centres(C.PRIMARY_LOCALISATION)
    schemes["beam"] = {h: (cs[h], "beam", 0.0) for h in cs}
    return schemes


def cmd_wow_analyse(a):
    C.EVENTS[:] = C.events_variant(a.events)  # in place, so every module sees the variant
    qc = F.query_centres()
    tabs = {h: load_box(Path(a.inp) / f"wow_{h}.csv", qc[h]) for h in ("pos", "neg")}
    t, summ = J.analyse(tabs, wow_schemes(), n_mc=a.n_mc)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    t.write(str(out / "wow_stars.csv"), format="ascii.csv", overwrite=True)
    J.candidates(t).write(str(out / "wow_candidates.csv"), format="ascii.csv", overwrite=True)
    J.write_json({"field": "wow", "n_stars": len(t), "summary": summ}, out / "wow_summary.json")
    print(json.dumps(summ, indent=1)[:3000])


def _one_control(f, out: Path, n_mc: int, keep_raw: bool) -> dict:
    err_s = C.LOCALISATIONS[C.PRIMARY_LOCALISATION]["ra_err_s"]
    try:
        with ThreadPoolExecutor(max_workers=2) as ex:  # both horns at once
            paths = {h: ex.submit(run_query, F.box_adql(f[h]), out / "raw" / f"{f['id']}_{h}.csv")
                     for h in ("pos", "neg")}
            tabs = {h: load_box(paths[h].result(), f[h]) for h in ("pos", "neg")}
        schemes = {"primary_loc": {h: (f[h], "loc", err_s) for h in ("pos", "neg")},
                   "beam": {h: (f[h], "beam", 0.0) for h in ("pos", "neg")}}
        t, summ = J.analyse(tabs, schemes, n_mc=n_mc)
        cand = J.candidates(t)
        if len(cand):
            (out / "candidates").mkdir(exist_ok=True)
            cand.write(str(out / "candidates" / f"{f['id']}.csv"), format="ascii.csv", overwrite=True)
        rec = {"id": f["id"], "l": f["l"], "b": f["b"], "n_stars": len(t), "summary": summ}
    except Exception as e:  # record failure, keep going
        rec = {"id": f["id"], "l": f["l"], "b": f["b"], "error": str(e)[:500]}
    if not keep_raw:
        for h in ("pos", "neg"):
            for ext in (".csv", ".provenance.json"):
                (out / "raw" / f"{f['id']}_{h}{ext}").unlink(missing_ok=True)
    return rec


def cmd_controls(a):
    ctl = F.control_fields(a.n_fields)
    mine = ctl[a.chunk::a.nchunks]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    log = out / f"controls_chunk{a.chunk:03d}.jsonl"
    done = set()
    if log.exists():
        done = {json.loads(l)["id"] for l in log.read_text().splitlines() if l.strip()}
    todo = [f for f in mine if f["id"] not in done]
    lock = threading.Lock()
    # several fields in flight per runner: the time is mostly spent waiting on the archive
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        for fu in as_completed([ex.submit(_one_control, f, out, a.n_mc, a.keep_raw) for f in todo]):
            rec = fu.result()
            with lock, log.open("a") as fh:
                fh.write(json.dumps(rec, default=float) + "\n")
            print(rec["id"], rec.get("error", "ok"), flush=True)


def cmd_summarize(a):
    wow = json.loads((Path(a.wow) / "wow_summary.json").read_text())["summary"]
    recs = []
    for pat in a.controls:
        for fn in glob.glob(str(Path(pat) / "**" / "controls_chunk*.jsonl"), recursive=True):
            recs += [json.loads(l) for l in Path(fn).read_text().splitlines() if l.strip()]
    good = [r for r in recs if "summary" in r]
    report = {"n_controls": len(good), "n_failed": len(recs) - len(good), "metrics": {}}
    pairs = [("mendez2025_loc", "primary_loc"), ("beam", "beam")]
    for wscheme, cscheme in pairs:
        for key, val in wow[wscheme].items():
            if not isinstance(val, (int, float)):
                continue
            ctl = np.array([r["summary"][cscheme][key] for r in good])
            if ctl.size == 0:
                continue
            report["metrics"][f"{wscheme}:{key}"] = {
                "wow": val, "control_median": float(np.median(ctl)),
                "control_p95": float(np.percentile(ctl, 95)),
                "p_value_ge": float((1 + np.sum(ctl >= val)) / (1 + ctl.size))}
    J.write_json(report, Path(a.out) / "summary_vs_controls.json")
    for k, v in report["metrics"].items():
        if "E_joint" in k or "E_ell" in k or "E_rv" in k:
            print(f"{k:55s} wow={v['wow']:.3g} ctl_med={v['control_median']:.3g} p={v['p_value_ge']:.3f}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="wow-schelling")
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("frames"); s.add_argument("--out", default="results/gaia_dr4"); s.set_defaults(fn=cmd_frames)
    s = sp.add_parser("wow-query"); s.add_argument("--out", default="results/gaia_dr4/wow"); s.set_defaults(fn=cmd_wow_query)
    s = sp.add_parser("wow-analyse"); s.add_argument("--in", dest="inp", default="results/gaia_dr4/wow")
    s.add_argument("--out", default="results/gaia_dr4/wow"); s.add_argument("--n-mc", type=int, default=2048)
    s.add_argument("--events", choices=["primary", "alt"], default="primary")
    s.set_defaults(fn=cmd_wow_analyse)
    s = sp.add_parser("controls"); s.add_argument("--chunk", type=int, required=True)
    s.add_argument("--nchunks", type=int, required=True); s.add_argument("--n-fields", type=int, default=None)
    s.add_argument("--n-mc", type=int, default=512); s.add_argument("--workers", type=int, default=4)
    s.add_argument("--out", default="results/gaia_dr4/controls")
    s.add_argument("--keep-raw", action="store_true"); s.set_defaults(fn=cmd_controls)
    s = sp.add_parser("summarize"); s.add_argument("--wow", default="results/gaia_dr4/wow")
    s.add_argument("--controls", nargs="+", default=["results/gaia_dr4/controls"])
    s.add_argument("--out", default="results/gaia_dr4"); s.set_defaults(fn=cmd_summarize)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
