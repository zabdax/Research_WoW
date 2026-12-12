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
import astropy.units as u

from . import config as C
from . import fields as F
from . import joint as J
from . import physics as P
from .tap import run_query


def load_box(path, centre):
    """Load a circle query and keep the RA/Dec box it circumscribes."""
    t = J.load_csv(path)
    return t[F.in_box(t["ra"], t["dec"], centre)]


def query_box(centre, out: Path) -> Table:
    """Two-step horn query (see fields.box_adql): gaia_source circle first, then
    all_source_rvs for the source_ids that need it (finite catalogue RV or a systemic
    solution), merged by source_id. Writes <out>.csv (merged) plus <out>_gaiasource.csv and
    <out>_rvs.csv intermediates, each with TAP provenance from run_query."""
    from astropy.table import vstack
    run_query(F.box_adql(centre), Path(f"{out}_gaiasource.csv"))
    t = load_box(Path(f"{out}_gaiasource.csv"), centre)
    rv, _ = J.effective_rv(t)
    need = np.isfinite(np.asarray(t["radial_velocity"], float)) | J._has_systemic(t)
    ids = np.asarray(t["source_id"]).astype(np.int64)[need]
    parts = []
    for s in range(0, ids.size, 500):
        chunk = ids[s:s + 500]
        p = Path(f"{out}_rvs_{s // 500:03d}.csv")
        run_query(F.rvs_by_ids_adql(chunk), p)
        parts.append(J.load_csv(p))
        p.unlink(missing_ok=True)
    if parts:
        rvs = vstack(parts, metadata_conflicts="silent") if len(parts) > 1 else parts[0]
        t = F.merge_rvs(t, rvs)
    else:
        for c in F.RVS_COLUMNS:
            t[c] = np.full(len(t), np.nan)
    t.write(str(out) + ".csv", format="ascii.csv", overwrite=True)
    return t


def cmd_frames(a):
    from . import lo_frame as LF
    out = {"velocity_scenarios": C.VELOCITY_SCENARIOS, "fields": {}}
    for ver in C.LOCALISATIONS:
        for horn, c in F.horn_centres(ver).items():
            out["fields"][f"{ver}_{horn}"] = {
                "l": c.galactic.l.deg, "b": c.galactic.b.deg,
                "rows": {vs: P.frame_table(c, v_obs=v) for vs, v in C.VELOCITY_SCENARIOS.items()}}
    # 1977 second-LO reconstruction from the printout (tracking frame + zero point)
    out["lo_reconstruction"] = {"fit": LF.fit_all(), "rotation_speed_fit": LF.fit_rotation_speed(),
                                "wow_velocity": {str(z): LF.wow_velocity(z) for z in (120.1, 120.0)},
                                "frequency_versions": LF.frequency_versions(),
                                "diagnostics": LF.diagnostics()}
    J.write_json(out, Path(a.out) / "frame_test.json")
    for vs in C.VELOCITY_SCENARIOS:
        print("velocity scenario:", vs, C.VELOCITY_SCENARIOS[vs])
        for r in out["fields"][f"{C.PRIMARY_LOCALISATION}_pos"]["rows"][vs]:
            print(f"  {r['frame']:30s} v_pred={r['v_pred_kms']:+8.1f}  obs-pred={r['obs_minus_pred_kms']:+7.1f}  x{r['tolerance_multiples']:.1f}")
    for k, v in out["lo_reconstruction"]["fit"]["frames"].items():
        print(f"  LO fit {k:24s} rms={v['rms_resid_khz']:.2f} kHz  zero point={v['fitted_f2LOc_mhz']:.4f} MHz")


def cmd_wow_query(a):
    with ThreadPoolExecutor(max_workers=2) as ex:  # both horns at once
        futs = {ex.submit(query_box, c, Path(a.out) / f"wow_{horn}"): horn
                for horn, c in F.query_centres().items()}
        for fu in as_completed(futs):
            fu.result()
            print("saved", futs[fu])
    anomaly_queries(F.query_centres(), Path(a.out) / "anom")
    print("saved anomaly layers")


NSS_TABLES = ("nss_two_body_orbit", "nss_acceleration_astro")


def anomaly_queries(centres: dict, prefix: Path) -> dict:
    """Run the anomaly-layer queries for both horns; returns {kind_horn: path}."""
    from . import anomalies as A
    paths = {}
    with ThreadPoolExecutor(max_workers=3) as ex:
        futs = {}
        for h, c in centres.items():
            for tab in NSS_TABLES:
                futs[ex.submit(run_query, A.nss_adql(c, tab), Path(f"{prefix}_{tab}_{h}.csv"))] = f"{tab}_{h}"
            futs[ex.submit(A.ir_query, c, Path(f"{prefix}_ir_{h}.csv"), run_query)] = f"ir_{h}"
        for fu in as_completed(futs):
            paths[futs[fu]] = fu.result()
    return paths


def load_anomaly_tables(paths: dict):
    from astropy.table import vstack
    def stack(keys):
        ts = [J.load_csv(paths[k]) for k in keys if Path(paths[k]).stat().st_size > 0]
        ts = [t for t in ts if len(t)]
        if not ts:
            return J.Table()
        from astropy.table import unique
        # the two horns' query circles overlap: keep each source once
        return unique(vstack(ts, metadata_conflicts="silent"), keys="source_id")
    nss = {tab: stack([f"{tab}_pos", f"{tab}_neg"]) for tab in NSS_TABLES}
    ir = stack(["ir_pos", "ir_neg"])
    return nss, ir


def load_exo_ids(path) -> set:
    if not path or not Path(path).exists():
        return set()
    t = J.load_csv(path)
    return {int(x) for x in t["source_id"]}


def cmd_exo_table(a):
    from . import anomalies as A
    run_query(A.EXOPLANET_TABLE_ADQL, Path(a.out))
    print("saved", a.out)


def wow_schemes():
    schemes = {}
    for ver, v in C.LOCALISATIONS.items():
        cs = F.horn_centres(ver)
        schemes[f"{ver}_loc"] = {h: (cs[h], "loc", v["ra_err_s"]) for h in cs}
    cs = F.horn_centres(C.PRIMARY_LOCALISATION)
    schemes["beam"] = {h: (cs[h], "beam", 0.0) for h in cs}
    schemes["beam_gdec"] = {h: (cs[h], "beam_gdec", 0.0) for h in cs}
    return schemes


def cmd_wow_analyse(a):
    C.EVENTS[:] = C.events_variant(a.events)  # in place, so every module sees the variant
    qc = F.query_centres()
    tabs = {h: load_box(Path(a.inp) / f"wow_{h}.csv", qc[h]) for h in ("pos", "neg")}
    t, summ = J.analyse(tabs, wow_schemes(), n_mc=a.n_mc, variants=True)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    t.write(str(out / "wow_stars.csv"), format="ascii.csv", overwrite=True)
    J.candidates(t).write(str(out / "wow_candidates.csv"), format="ascii.csv", overwrite=True)
    rec = {"field": "wow", "n_stars": len(t), "summary": summ}
    anom_paths = {f"{k}_{h}": Path(a.inp) / f"anom_{k}_{h}.csv" for k in (*NSS_TABLES, "ir") for h in ("pos", "neg")}
    if all(p.exists() for p in anom_paths.values()):
        from . import anomalies as A
        nss, ir = load_anomaly_tables(anom_paths)
        rec["anomalies"], rec["anomaly_flags"] = A.anomaly_summary(t, nss, ir, load_exo_ids(a.exo), wow_schemes(), qc)
    J.write_json(rec, out / "wow_summary.json")
    print(json.dumps(rec.get("anomalies", summ), indent=1)[:3000])


def _one_control(f, out: Path, n_mc: int, keep_raw: bool, exo_ids: set | None = None) -> dict:
    err_s = C.LOCALISATIONS[C.PRIMARY_LOCALISATION]["ra_err_s"]
    try:
        with ThreadPoolExecutor(max_workers=2) as ex:  # both horns at once
            futs = {h: ex.submit(query_box, f[h], out / "raw" / f"{f['id']}_{h}") for h in ("pos", "neg")}
            tabs = {h: futs[h].result() for h in ("pos", "neg")}
        schemes = {"primary_loc": {h: (f[h], "loc", err_s) for h in ("pos", "neg")},
                   "beam": {h: (f[h], "beam", 0.0) for h in ("pos", "neg")},
                   "beam_gdec": {h: (f[h], "beam_gdec", 0.0) for h in ("pos", "neg")}}
        # variants on every control field too, so each alternative treatment gets its own
        # control calibration (variant unions on RV stars only: joint statistic identical)
        t, summ = J.analyse(tabs, schemes, n_mc=n_mc, variants=True, variant_rv_only=True)
        cand = J.candidates(t)
        if len(cand):
            (out / "candidates").mkdir(exist_ok=True)
            cand.write(str(out / "candidates" / f"{f['id']}.csv"), format="ascii.csv", overwrite=True)
        rec = {"id": f["id"], "l": f["l"], "b": f["b"], "n_stars": len(t), "summary": summ}
        try:
            from . import anomalies as A
            qc = {h: f[h] for h in ("pos", "neg")}
            ap = anomaly_queries(qc, out / "raw" / f"{f['id']}_anom")
            nss, ir = load_anomaly_tables(ap)
            rec["anomalies"], flags = A.anomaly_summary(t, nss, ir, exo_ids or set(), schemes, qc)
            if any(flags.values()):
                rec["anomaly_flags"] = flags
            if not keep_raw:  # includes the two-step infrared intermediates (_stars, _wise)
                for q in (out / "raw").glob(f"{f['id']}_anom*"):
                    q.unlink(missing_ok=True)
        except Exception as e:  # anomaly layers are additive; keep the core record
            rec["anomaly_error"] = str(e)[:300]
    except Exception as e:  # record failure, keep going
        rec = {"id": f["id"], "l": f["l"], "b": f["b"], "error": str(e)[:500]}
    if not keep_raw:
        for p in (out / "raw").glob(f"{f['id']}_*"):
            if p.is_file():
                p.unlink(missing_ok=True)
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
        exo = load_exo_ids(a.exo)
        for fu in as_completed([ex.submit(_one_control, f, out, a.n_mc, a.keep_raw, exo) for f in todo]):
            rec = fu.result()
            with lock, log.open("a") as fh:
                fh.write(json.dumps(rec, default=float) + "\n")
            print(rec["id"], rec.get("error", "ok"), flush=True)


def familywise_min_p(wow: dict, good: list, pairs) -> dict:
    """Calibrate the smallest p-value over many correlated statistics (min-p method).

    Each control field is treated as a pseudo-Wow! field: its p-value on every statistic is computed
    against the other controls (leave one out), and its minimum over a family of statistics is
    recorded. The family-wise p of the Wow! field is the fraction of controls whose minimum is at
    least as small as the Wow! field's minimum. Families: all statistics; the strict (barycentre-
    corrected) tolerance only; the primary velocity only."""
    keys, W, X = [], [], []
    for wscheme, cscheme in pairs:
        for key, val in wow[wscheme].items():
            if not isinstance(val, (int, float)) or key in ("n_eff",) or key.startswith("n_eff"):
                continue
            vals = [r["summary"].get(cscheme, {}).get(key) for r in good]
            if any(v is None for v in vals):
                continue
            keys.append(f"{wscheme}:{key}")
            W.append(float(val))
            X.append(np.array(vals, float))
    if not keys:
        return {}
    X = np.vstack(X)                                    # (n_stat, n_ctl)
    W = np.array(W)
    n = X.shape[1]
    # leave-one-out p of control j: (1 + #{i != j: x_i >= x_j}) / n
    ranks = np.empty_like(X)
    for k in range(X.shape[0]):
        x = X[k]
        srt = np.sort(x)
        ranks[k] = (n - np.searchsorted(srt, x, side="left")) - 1   # others >= x_j
    p_ctl = (1 + ranks) / n
    p_wow = (1 + np.sum(X >= W[:, None], axis=1)) / (1 + n)
    fams = {"all": np.ones(len(keys), bool),
            "strict_tolerance": np.array(["barycentre_corrected" in k or "E_ell" in k for k in keys]),
            "primary_velocity_strict": np.array([("barycentre_corrected" in k and "__" not in k.split(":")[1]) or
                                                 ("E_ell" in k and "__" not in k.split(":")[1]) for k in keys])}
    out = {}
    for name, sel in fams.items():
        mw = float(p_wow[sel].min())
        mc = p_ctl[sel].min(axis=0)
        out[name] = {"n_statistics": int(sel.sum()), "wow_min_p": mw,
                     "wow_min_p_statistic": keys[int(np.flatnonzero(sel)[np.argmin(p_wow[sel])])],
                     "familywise_p": float((1 + np.sum(mc <= mw)) / (1 + n))}
    return out


def cmd_summarize(a):
    wow = json.loads((Path(a.wow) / "wow_summary.json").read_text())["summary"]
    recs = []
    for pat in a.controls:
        for fn in glob.glob(str(Path(pat) / "**" / "controls_chunk*.jsonl"), recursive=True):
            recs += [json.loads(l) for l in Path(fn).read_text().splitlines() if l.strip()]
    good = [r for r in recs if "summary" in r]
    report = {"n_controls": len(good), "n_failed": len(recs) - len(good), "metrics": {}}
    pairs = [("mendez2025_loc", "primary_loc"), ("beam", "beam"), ("beam_gdec", "beam_gdec")]
    # longitude-matched subsets of the same control fields (review): the joint statistic depends on
    # the angle to each supernova and on Galactic rotation, both of which vary with longitude
    wl = float(F.wow_centre().galactic.l.wrap_at(180 * u.deg).deg)
    lon = np.array([((r["l"] + 180) % 360) - 180 for r in good])
    subsets = {"all": np.ones(len(good), bool), "l_4_to_20": (lon >= 4) & (lon <= 20), "l_positive": lon > 0}
    report["wow_l_deg"] = wl
    report["subset_sizes"] = {k: int(v.sum()) for k, v in subsets.items()}
    report["subsets"] = {k: {} for k in subsets if k != "all"}
    for wscheme, cscheme in pairs:
        for key, val in wow[wscheme].items():
            if not isinstance(val, (int, float)):
                continue
            vals = [r["summary"].get(cscheme, {}).get(key) for r in good]
            if any(v is None for v in vals):  # metric computed for the Wow! field only
                continue
            ctl = np.array(vals, float)
            if ctl.size == 0:
                continue
            report["metrics"][f"{wscheme}:{key}"] = {
                "wow": val, "control_median": float(np.median(ctl)),
                "control_p95": float(np.percentile(ctl, 95)),
                "p_value_ge": float((1 + np.sum(ctl >= val)) / (1 + ctl.size)),
                "frac_controls_below_1e-8": float(np.mean(ctl < 1e-8))}
            for sname, sel in subsets.items():
                if sname == "all" or not sel.any():
                    continue
                cs = ctl[sel]
                report["subsets"][sname][f"{wscheme}:{key}"] = {
                    "control_median": float(np.median(cs)), "control_p95": float(np.percentile(cs, 95)),
                    "p_value_ge": float((1 + np.sum(cs >= val)) / (1 + cs.size))}
    report["familywise"] = familywise_min_p(wow, good, pairs)
    wow_rec = json.loads((Path(a.wow) / "wow_summary.json").read_text())
    if "anomalies" in wow_rec:
        ga = [r for r in good if "anomalies" in r]
        report["n_controls_with_anomalies"] = len(ga)
        report["wow_anomaly_flags"] = wow_rec.get("anomaly_flags", {})
        for wscheme, cscheme in pairs:
            for key, val in wow_rec["anomalies"][wscheme].items():
                ctl = np.array([r["anomalies"][cscheme][key] for r in ga])
                if ctl.size:
                    report["metrics"][f"anomaly:{wscheme}:{key}"] = {
                        "wow": val, "control_median": float(np.median(ctl)),
                        "control_p95": float(np.percentile(ctl, 95)),
                        "p_value_ge": float((1 + np.sum(ctl >= val)) / (1 + ctl.size))}
    J.write_json(report, Path(a.out) / "summary_vs_controls.json")
    for k, v in report["metrics"].items():
        if "E_joint" in k or "E_ell" in k or "E_rv" in k or k.startswith("anomaly:"):
            print(f"{k:55s} wow={v['wow']:.3g} ctl_med={v['control_median']:.3g} p={v['p_value_ge']:.3f}")


def cmd_geometry(a):
    from . import geometry_checks as G
    r = G.run(a.stars, a.out)
    print(json.dumps({k: v for k, v in r.items() if k != "events"}, indent=1))


def cmd_inject(a):
    from . import injection as I
    res = I.run(a.stars, a.controls, a.out, n_per=a.n_per, n_mc=a.n_mc)
    for w, r in res["windows"].items():
        for q in ("p95", "p99"):
            print(f"{w} {q}: efficiency {r[q]['efficiency']:.3f} {r[q]['ci95']}  "
                  f"x RV completeness {r[q]['efficiency_times_rv_completeness']:.3f}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="wow-schelling")
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("frames"); s.add_argument("--out", default="results/gaia_dr4"); s.set_defaults(fn=cmd_frames)
    s = sp.add_parser("wow-query"); s.add_argument("--out", default="results/gaia_dr4/wow"); s.set_defaults(fn=cmd_wow_query)
    s = sp.add_parser("wow-analyse"); s.add_argument("--in", dest="inp", default="results/gaia_dr4/wow")
    s.add_argument("--out", default="results/gaia_dr4/wow"); s.add_argument("--n-mc", type=int, default=2048)
    s.add_argument("--events", choices=["primary", "alt"], default="primary")
    s.add_argument("--exo", default=None, help="CSV of gaiadr4.gaia_exoplanet_candidates (exo-table)")
    s.set_defaults(fn=cmd_wow_analyse)
    s = sp.add_parser("controls"); s.add_argument("--chunk", type=int, required=True)
    s.add_argument("--nchunks", type=int, required=True); s.add_argument("--n-fields", type=int, default=None)
    s.add_argument("--n-mc", type=int, default=512); s.add_argument("--workers", type=int, default=4)
    s.add_argument("--out", default="results/gaia_dr4/controls")
    s.add_argument("--keep-raw", action="store_true")
    s.add_argument("--exo", default=None, help="CSV of gaiadr4.gaia_exoplanet_candidates (exo-table)")
    s.set_defaults(fn=cmd_controls)
    s = sp.add_parser("exo-table"); s.add_argument("--out", default="results/gaia_dr4/exoplanet_candidates.csv")
    s.set_defaults(fn=cmd_exo_table)
    s = sp.add_parser("summarize"); s.add_argument("--wow", default="results/gaia_dr4/wow")
    s.add_argument("--controls", nargs="+", default=["results/gaia_dr4/controls"])
    s.add_argument("--out", default="results/gaia_dr4"); s.set_defaults(fn=cmd_summarize)
    s = sp.add_parser("geometry"); s.add_argument("--stars", default="results/gaia_dr4/wow/wow_stars.csv")
    s.add_argument("--out", default="results/gaia_dr4/wow"); s.set_defaults(fn=cmd_geometry)
    s = sp.add_parser("inject"); s.add_argument("--stars", default="results/gaia_dr4/wow/wow_stars.csv")
    s.add_argument("--controls", default="results/gaia_dr4/controls")
    s.add_argument("--out", default="results/gaia_dr4/injection")
    s.add_argument("--n-per", type=int, default=500); s.add_argument("--n-mc", type=int, default=512)
    s.set_defaults(fn=cmd_inject)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
