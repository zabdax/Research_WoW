"""Per-field analysis: identical code path for the Wow! field and every control field."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from astropy.coordinates import SkyCoord
from astropy.table import Table
import astropy.units as u

from . import config as C
from . import physics as P
from .fields import membership_weight


def load_csv(path: Path) -> Table:
    t = Table.read(str(path), format="ascii.csv")
    for c in t.colnames:  # masked -> NaN for numeric columns
        if t[c].dtype.kind in "fiu" and hasattr(t[c], "mask"):
            t[c] = np.ma.filled(t[c].astype(float), np.nan)
    return t


def _vsuffix(scenario: str) -> str:
    return "" if scenario == C.PRIMARY_VELOCITY else "__" + scenario


def star_probabilities(t: Table, n_mc: int = 512, seed: int = C.RNG_SEED, chunk: int = 1000,
                       method: str = "exact") -> dict:
    """Per-star match probabilities. Returns dict of arrays aligned with t."""
    n = len(t)
    rng = np.random.default_rng(seed)
    res = {}
    for k, tol in C.RV_TOLERANCES.items():  # primary velocity keeps the plain key names
        for vs, vt in C.VELOCITY_SCENARIOS.items():
            res["p_rv_" + k + _vsuffix(vs)] = P.rv_match_prob(t["radial_velocity"], t["radial_velocity_error"],
                                                              tol, v_target=vt)
    plx = np.asarray(t["parallax"], float)
    eplx = np.asarray(t["parallax_error"], float)
    ok = np.isfinite(plx) & np.isfinite(eplx)
    d_med = np.full(n, np.nan)
    for ev in C.EVENTS:
        for w in C.REACTION_WINDOWS_YR:
            res[f"p_ell_{ev['name']}_w{w:g}"] = np.full(n, np.nan)
        res[f"tcross_{ev['name']}"] = np.full(n, np.nan)
    idx = np.flatnonzero(ok)
    for s in range(0, idx.size, chunk):
        ii = idx[s:s + chunk]
        sc = SkyCoord(np.asarray(t["ra"])[ii] * u.deg, np.asarray(t["dec"])[ii] * u.deg)
        if method == "exact":  # closed-form distance interval; only event uncertainties sampled
            post = P.DistancePosterior(plx[ii], eplx[ii])
            d_med[ii] = post.median()
            for ev in C.EVENTS:
                for w in C.REACTION_WINDOWS_YR:
                    p, tc = P.ellipsoid_match_prob_exact(sc, post, ev, w, n_ev=n_mc,
                                                         rng=np.random.default_rng(seed + 7))
                    res[f"p_ell_{ev['name']}_w{w:g}"][ii] = p
                res[f"tcross_{ev['name']}"][ii] = tc
        else:  # brute-force Monte Carlo, kept as an independent cross-check
            d = P.sample_distances(plx[ii], eplx[ii], n=n_mc, rng=rng)
            d_med[ii] = np.median(d, axis=1)
            for ev in C.EVENTS:
                for w in C.REACTION_WINDOWS_YR:
                    p, tc = P.ellipsoid_match_prob(sc, d, ev, w, rng=np.random.default_rng(seed + 7))
                    res[f"p_ell_{ev['name']}_w{w:g}"][ii] = p
                res[f"tcross_{ev['name']}"][ii] = tc
    res["d_med_kpc"] = d_med
    for w in C.REACTION_WINDOWS_YR:
        ps = np.vstack([np.nan_to_num(res[f"p_ell_{e['name']}_w{w:g}"]) for e in C.EVENTS])
        res[f"p_ell_any_w{w:g}"] = np.where(ok, 1 - np.prod(1 - ps, axis=0), np.nan)
    for k, f in C.FLUX_SCENARIOS_JY.items():
        res[f"eirp_min_W_{k}"] = P.min_eirp_w(d_med, f)
    return res


def field_summary(t: Table, probs: dict, weights: dict[str, np.ndarray]) -> dict:
    """Expected numbers of matching stars, per membership scheme. Horns are already merged."""
    w_primary = f"w{C.PRIMARY_REACTION_WINDOW_YR:g}"
    has_rv = np.isfinite(np.asarray(t["radial_velocity"], float))
    out = {}
    for scheme, m in weights.items():
        s = {"n_eff": float(m.sum()), "n_eff_with_rv": float(m[has_rv].sum())}
        for w in C.REACTION_WINDOWS_YR:
            pe = np.nan_to_num(probs[f"p_ell_any_w{w:g}"])
            s[f"E_ell_w{w:g}"] = float((m * pe).sum())
            for k in C.RV_TOLERANCES:
                for vs in C.VELOCITY_SCENARIOS:
                    sx = _vsuffix(vs)
                    pr = np.nan_to_num(probs["p_rv_" + k + sx])
                    s[f"E_joint_{k}_w{w:g}{sx}"] = float((m * pr * pe).sum())
                    s[f"max_joint_{k}_w{w:g}{sx}"] = float((m * pr * pe).max()) if len(m) else 0.0
        for k in C.RV_TOLERANCES:
            for vs in C.VELOCITY_SCENARIOS:
                sx = _vsuffix(vs)
                s[f"E_rv_{k}{sx}"] = float((m * np.nan_to_num(probs["p_rv_" + k + sx])).sum())
        s["primary_window"] = w_primary
        out[scheme] = s
    return out


def analyse(horn_tables: dict[str, Table], centres_by_scheme: dict[str, dict[str, tuple[SkyCoord, str, float]]],
            n_mc: int = 512, method: str = "exact") -> tuple[Table, dict]:
    """horn_tables: {'pos': Table, 'neg': Table}.
    centres_by_scheme: {scheme: {horn: (centre, kind, ra_err_s)}}.
    Returns merged star table (with probabilities and weights) and summary."""
    merged = []
    for horn, t in horn_tables.items():
        t = t.copy()
        t["horn"] = np.full(len(t), horn)  # also valid for an empty horn table
        merged.append(t)
    from astropy.table import vstack
    t = vstack(merged, metadata_conflicts="silent")
    # a star can fall in both query boxes only if boxes overlap (they do not); keep unique ids anyway
    probs = star_probabilities(t, n_mc=n_mc, method=method)
    for k, v in probs.items():
        t[k] = v
    weights = {}
    for scheme, horns in centres_by_scheme.items():
        m = np.zeros(len(t))
        for horn, (centre, kind, err) in horns.items():
            sel = np.asarray(t["horn"]) == horn
            m[sel] = membership_weight(t["ra"][sel], t["dec"][sel], centre, kind, err)
        t["m_" + scheme] = m
        weights[scheme] = m
    return t, field_summary(t, probs, weights)


def candidates(t: Table, min_weight: float = 0.05, min_p: float = 0.05) -> Table:
    mcols = [c for c in t.colnames if c.startswith("m_")]
    mmax = np.max(np.vstack([np.asarray(t[c]) for c in mcols]), axis=0)
    pr = np.nan_to_num(np.asarray(t["p_rv_barycentre_corrected"]))
    pe = np.nan_to_num(np.asarray(t[f"p_ell_any_w{max(C.REACTION_WINDOWS_YR):g}"]))
    return t[(mmax >= min_weight) & ((pr >= min_p) | (pe >= min_p))]


def write_json(obj, path: Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, indent=2, default=float))
