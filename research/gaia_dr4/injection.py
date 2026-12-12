"""Injection-recovery test: how often would the joint test find a real synchronised sender?

A synthetic sender is planted in the Wow! beam with the properties the hypothesis requires:
  * it lies on the SETI Ellipsoid of one of the six events, at a reaction lag drawn uniformly in
    [0, window] (true event distance and date drawn from their adopted uncertainties);
  * its true radial velocity equals the true signal velocity, drawn from the measured value and
    its error (the sender-frame convention).
Its position, parallax error and RV error are copied from a real Gaia DR4 beam star with a radial
velocity, chosen among the stars nearest in distance to the planted one, with probability
proportional to beam weight (so senders follow the beam response). Observed parallax and RV are
the true values plus Gaussian noise with those errors. The planted stars then go through the same
code as the real stars (joint.star_probabilities). A sender is recovered when its single-star joint
score (beam weight x p_rv x p_ell_any) exceeds a threshold set by the control fields: the 95th or
99th percentile of the largest single-star joint score over the control fields (a 5% or 1%
false-alarm rate per field).

Every distribution here comes from config (event constants, velocity and its error, windows) or
from the catalogue itself; the only choices are the number of injections and the template pool
size, which are arguments.
"""
from __future__ import annotations

import glob
import json
from pathlib import Path

import numpy as np
from astropy.coordinates import SkyCoord
from astropy.table import Table
import astropy.units as u

from . import config as C
from . import physics as P
from . import joint as J

KEY = "max_joint_barycentre_corrected_w{w:g}"


def control_values(controls_dir: str) -> dict:
    recs = []
    for fn in glob.glob(str(Path(controls_dir) / "**" / "controls_chunk*.jsonl"), recursive=True):
        recs += [json.loads(l) for l in Path(fn).read_text().splitlines() if l.strip()]
    good = [r for r in recs if "summary" in r]
    return {f"w{w:g}": np.array([r["summary"]["beam"][KEY.format(w=w)] for r in good], float)
            for w in C.REACTION_WINDOWS_YR}


def control_thresholds(controls_dir: str, quantiles=(95, 99)) -> dict:
    vals = control_values(controls_dir)
    out = {"n_controls": int(len(next(iter(vals.values()))))}
    for w, v in vals.items():
        out[w] = {f"p{q}": float(np.percentile(v, q)) for q in quantiles}
    return out


def threshold_checks(vals: dict, scores: dict, rng: np.random.Generator, n_boot: int = 1000) -> dict:
    """Finite-sample checks of the control-set thresholds.
    split-half: threshold from a random half of the controls, false-alarm rate on the other half.
    bootstrap: resample the controls, recompute the threshold and the recovery of the injections."""
    out = {}
    for w, v in vals.items():
        r = {}
        for q in (95, 99):
            far = []
            for _ in range(200):
                perm = rng.permutation(v.size)
                a, b = v[perm[: v.size // 2]], v[perm[v.size // 2:]]
                far.append(float(np.mean(b > np.percentile(a, q))))
            boot_thr, boot_eff = [], []
            for _ in range(n_boot):
                tb = np.percentile(rng.choice(v, v.size, replace=True), q)
                boot_thr.append(tb)
                boot_eff.append(float(np.mean(scores[w] > tb)))
            r[f"p{q}"] = {"nominal_far": 1 - q / 100, "split_half_far_mean": float(np.mean(far)),
                          "split_half_far_range": [float(np.percentile(far, 2.5)), float(np.percentile(far, 97.5))],
                          "threshold_ci95": [float(np.percentile(boot_thr, 2.5)), float(np.percentile(boot_thr, 97.5))],
                          "efficiency_ci95_threshold": [float(np.percentile(boot_eff, 2.5)), float(np.percentile(boot_eff, 97.5))]}
        out[w] = r
    return out


def _templates(stars: Table) -> Table:
    rv, rve = J.effective_rv(stars)  # systemic velocity where DR4 publishes one
    keep = (np.isfinite(rv) & np.isfinite(rve)
            & np.isfinite(np.asarray(stars["parallax_error"], float))
            & (np.asarray(stars["m_beam"], float) > 0) & np.isfinite(np.asarray(stars["d_med_kpc"], float)))
    return stars[keep]


def plant(stars: Table, n_per: int, rng: np.random.Generator, pool: int = 20) -> Table:
    """Planted senders: n_per for every (event, window) pair."""
    tpl = _templates(stars)
    tpl_rve = J.effective_rv(tpl)[1]  # planted measurement errors follow the effective RVs
    t_d = np.asarray(tpl["d_med_kpc"], float)
    t_m = np.asarray(tpl["m_beam"], float)
    t_pos = SkyCoord(np.asarray(tpl["ra"], float) * u.deg, np.asarray(tpl["dec"], float) * u.deg)
    v0, verr = C.VELOCITY_SCENARIOS[C.PRIMARY_VELOCITY], C.V_HELIO_ERR
    rows = []
    for ev in C.EVENTS:
        evc = SkyCoord(ev["ra"], ev["dec"])
        cos_all = np.cos(t_pos.separation(evc).rad)
        for w in C.REACTION_WINDOWS_YR:
            D = P.sample_event_distance(ev["dist"], n_per, rng)
            t_e = ev["t_earth"] + ev["t_err"] * rng.standard_normal(n_per)
            lag = rng.uniform(0.0, w, n_per)
            tau = C.EVENT_YEAR - lag - t_e
            # position first (beam-weighted), then the distance at that position, then the
            # template pool nearest in distance supplies the measurement errors
            for k in range(n_per):
                j0 = rng.choice(t_m.size, p=t_m / t_m.sum())
                d = float(P.ellipsoid_distance_for_delay(tau[k], D[k], cos_all[j0]))
                near = np.argsort(np.abs(np.log(t_d / d)))[:pool]
                je = rng.choice(near)
                s_plx = float(tpl["parallax_error"][je])
                # the catalogue parallax carries the DR4 bias of a star like the template; the
                # pipeline then removes it exactly as for real stars
                bias = float(np.nan_to_num(tpl["tentative_parallax_bias"][je])) if "tentative_parallax_bias" in tpl.colnames else 0.0
                # generation uses the same total stellar uncertainty the detector assumes
                # (effective error with the config floor), so sim and detector share one model
                s_rv = float(max(tpl_rve[je], C.RV_ERROR_FLOOR_KMS))
                # latent true signal velocity drawn from its posterior given the observed
                # signal velocity (flat-prior Gaussian measurement model, as in the detector)
                v_true = v0 + verr * rng.standard_normal()
                rows.append({
                    "source_id": -(len(rows) + 1), "event": ev["name"], "window": w,
                    "ra": float(tpl["ra"][j0]), "dec": float(tpl["dec"][j0]), "m_beam": float(t_m[j0]),
                    "d_true_kpc": d, "lag_yr": float(lag[k]),
                    "D_true_kpc": float(D[k]), "t_e_true": float(t_e[k]), "cos_theta": float(cos_all[j0]),
                    "template_d_kpc": float(t_d[je]),
                    "parallax": 1.0 / d + C.PARALLAX_ZERO_POINT_MAS + bias + s_plx * rng.standard_normal(),
                    "parallax_error": s_plx, "tentative_parallax_bias": bias,
                    "phot_g_mean_mag": float(tpl["phot_g_mean_mag"][je]) if "phot_g_mean_mag" in tpl.colnames else np.nan,
                    "radial_velocity": v_true + s_rv * rng.standard_normal(),
                    "radial_velocity_error": s_rv})
    return Table(rows=rows)


def completeness(stars: Table, d: np.ndarray, width: float = 0.2) -> np.ndarray:
    """Beam-weighted fraction of Gaia sources near distance d (|ln ratio| < width) that have an RV."""
    sd = np.asarray(stars["d_med_kpc"], float)
    m = np.asarray(stars["m_beam"], float)
    _rv, _rve = J.effective_rv(stars)
    has = np.isfinite(_rv) & np.isfinite(_rve)
    ok = np.isfinite(sd) & (m > 0)
    sd, m, has = sd[ok], m[ok], has[ok]
    out = np.full(d.size, np.nan)
    for i, di in enumerate(d):
        sel = np.abs(np.log(sd / di)) < width
        if m[sel].sum() > 0:
            out[i] = float((m[sel] * has[sel]).sum() / m[sel].sum())
    return out


def _wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (float(c - h), float(c + h))


def run(stars_csv: str, controls_dir: str, out_dir: str, n_per: int = 500, n_mc: int = 512,
        seed: int = C.RNG_SEED + 99) -> dict:
    stars = J.load_csv(Path(stars_csv))
    rng = np.random.default_rng(seed)
    thr = control_thresholds(controls_dir)
    cvals = control_values(controls_dir)
    inj = plant(stars, n_per, rng)
    probs = J.star_probabilities(inj, n_mc=n_mc)
    m = np.asarray(inj["m_beam"], float)
    pr = np.nan_to_num(probs["p_rv_barycentre_corrected"])
    res = {"n_per_event_window": n_per, "n_injected": len(inj), "thresholds": thr, "windows": {}}
    inj["p_rv"] = pr
    inj["completeness_rv"] = completeness(stars, np.asarray(inj["d_true_kpc"], float))
    for w in C.REACTION_WINDOWS_YR:
        pe = np.nan_to_num(probs[f"p_ell_any_w{w:g}"])
        score = m * pr * pe
        inj[f"p_ell_any_w{w:g}"] = pe
        inj[f"score_w{w:g}"] = score
        sel = np.asarray(inj["window"], float) == w
        wres = {}
        for q, tv in thr[f"w{w:g}"].items():
            det = score > tv
            inj[f"det_{q}_w{w:g}"] = det & sel
            k, n = int(det[sel].sum()), int(sel.sum())
            per_ev = {}
            for ev in C.EVENTS:
                s2 = sel & (np.asarray(inj["event"]) == ev["name"])
                k2, n2 = int(det[s2].sum()), int(s2.sum())
                c2 = np.asarray(inj["completeness_rv"], float)[s2]
                per_ev[ev["name"]] = {"efficiency": k2 / n2, "ci95": _wilson(k2, n2), "n": n2,
                                      "median_d_pc": float(np.median(np.asarray(inj["d_true_kpc"])[s2]) * 1e3),
                                      "rv_completeness_median": float(np.nanmedian(c2))}
            comp = np.nan_to_num(np.asarray(inj["completeness_rv"], float)[sel])
            wres[q] = {"threshold": tv, "efficiency": k / n, "ci95": _wilson(k, n), "n": n,
                       "efficiency_times_rv_completeness": float(np.mean(det[sel] * comp)),
                       "per_event": per_ev}
        wres["median_p_rv"] = float(np.median(pr[sel]))
        wres["median_p_ell"] = float(np.median(pe[sel]))
        wres["median_beam_weight"] = float(np.median(m[sel]))
        res["windows"][f"w{w:g}"] = wres
    # recovery by observational precision (terciles over all planted senders, 5% FAR)
    snr = np.asarray(inj["parallax"], float) / np.asarray(inj["parallax_error"], float)
    erv = np.asarray(inj["radial_velocity_error"], float)
    res["by_precision"] = {}
    for w in C.REACTION_WINDOWS_YR:
        sel = np.asarray(inj["window"], float) == w
        det = np.asarray(inj[f"det_p95_w{w:g}"], bool)
        bp = {}
        for name, x in (("parallax_snr", snr), ("rv_error_kms", erv)):
            edges = np.percentile(x[sel], [0, 100 / 3, 200 / 3, 100])
            rows = []
            for lo, hi in zip(edges[:-1], edges[1:]):
                s2 = sel & (x >= lo) & (x <= hi)
                k2, n2 = int(det[s2].sum()), int(s2.sum())
                rows.append({"range": [float(lo), float(hi)], "efficiency": k2 / max(n2, 1), "ci95": _wilson(k2, n2), "n": n2})
            bp[name] = rows
        res["by_precision"][f"w{w:g}"] = bp
    scores = {f"w{w:g}": np.asarray(inj[f"score_w{w:g}"], float)[np.asarray(inj["window"], float) == w]
              for w in C.REACTION_WINDOWS_YR}
    res["threshold_checks"] = threshold_checks(cvals, scores, rng)
    d_ratio = np.abs(np.log(np.asarray(inj["template_d_kpc"], float) / np.asarray(inj["d_true_kpc"], float)))
    res["template_distance_mismatch_median_dex"] = float(np.median(d_ratio) / np.log(10))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    inj.write(str(out / "injections.csv"), format="ascii.csv", overwrite=True)
    J.write_json(res, out / "injection.json")
    return res
