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


def _col(t: Table, name: str, default=np.nan) -> np.ndarray:
    return np.asarray(t[name], float) if name in t.colnames else np.full(len(t), default)


def _has_systemic(t: Table) -> np.ndarray:
    if "has_systemic_rv" not in t.colnames:
        return np.zeros(len(t), bool)
    return np.array([str(v).strip().lower() in ("true", "1") for v in t["has_systemic_rv"]])


def effective_rv(t: Table) -> tuple[np.ndarray, np.ndarray]:
    """(RV, error) actually used in every velocity test.

    Where DR4 publishes a systemic velocity (has_systemic_rv and a finite
    all_source_rvs.radial_velocity_sys), that velocity and its error are used explicitly.
    gaia_source.radial_velocity is NOT assumed to be the systemic velocity: in the Wow! field
    it equals radial_velocity_sys only for radial_velocity_origin='rvs_two_body_orbit' sources
    and differs (by up to 6.7 km/s) for 'nss_two_body_orbit' origins. All other sources use
    the catalogue radial_velocity. Missing sys columns (older query outputs, planted stars)
    fall back to the catalogue value.
    """
    rv = _col(t, "radial_velocity").astype(float)
    rve = _col(t, "radial_velocity_error").astype(float)
    if "radial_velocity_sys" in t.colnames:
        sysrv, syse = _col(t, "radial_velocity_sys"), _col(t, "radial_velocity_sys_error")
        use = _has_systemic(t) & np.isfinite(sysrv) & np.isfinite(syse)
        rv = np.where(use, sysrv, rv)
        rve = np.where(use, syse, rve)
    return rv, rve


def rv_classes(t: Table) -> np.ndarray:
    """0 = no RV; 1 = single-star RV; 2 = systemic RV from a binary orbit (DR4 has_systemic_rv);
    3 = RV-variable without a systemic solution (Katz et al. 2023 criterion): probable unresolved
    binary whose catalogue RV need not be the centre-of-mass velocity."""
    _rv, _rve = effective_rv(t)
    cls = np.where(np.isfinite(_rv) & np.isfinite(_rve), 1, 0)  # usable RV: velocity + uncertainty
    cls[(cls == 1) & _has_systemic(t)] = 2
    pv, gof, ntr = _col(t, "rv_chisq_pvalue"), _col(t, "rv_renormalised_gof"), _col(t, "rv_nb_transits")
    var = ((pv <= C.RV_VARIABLE["chisq_pvalue_max"]) & (gof > C.RV_VARIABLE["gof_min"])
           & (ntr >= C.RV_VARIABLE["min_transits"]))
    cls[(cls == 1) & var] = 3
    return cls


def corrected_parallax(t: Table, treatment: str = C.PRIMARY_PARALLAX) -> tuple[np.ndarray, np.ndarray]:
    """(parallax, error) under a parallax treatment (config.PARALLAX_TREATMENTS)."""
    plx = np.asarray(t["parallax"], float) - C.PARALLAX_ZERO_POINT_MAS
    eplx = np.asarray(t["parallax_error"], float)
    if treatment == "none":
        return plx, eplx
    bias = np.nan_to_num(_col(t, "tentative_parallax_bias", 0.0))  # no model -> no correction
    if treatment == "dr4_bias":
        return plx - bias, eplx
    if treatment == "dr4_bias_syst":
        return plx - bias, np.hypot(eplx, bias)
    raise ValueError(treatment)


def _cm_tag(shift_mas: float) -> str:
    return f"plx_cm_{'p' if shift_mas > 0 else 'm'}{abs(shift_mas) * 1000:.0f}"


def star_probabilities(t: Table, n_mc: int = 512, seed: int = C.RNG_SEED, chunk: int = 1000,
                       method: str = "exact", parallax: str = C.PRIMARY_PARALLAX,
                       variants: bool = False, variant_rv_only: bool = False) -> dict:
    """Per-star match probabilities. Returns dict of arrays aligned with t.

    variants=True also gives the event union under the other parallax treatments, the earlier
    independent-events approximation, common-mode parallax shifts (config) and the alternative
    supernova constants, for the sensitivity comparison. With variant_rv_only=True (control
    fields) the variant unions are computed only for stars with a finite effective RV -- the
    joint statistic is unchanged (non-RV stars contribute exactly zero to it), while the
    timing-only variant expectations are not emitted for those fields. Velocity probabilities
    always use the effective (systemic where applicable) RV; 'p_rv_nofloor_*' repeats them
    with the catalogue errors unfloored."""
    n = len(t)
    rng = np.random.default_rng(seed)
    res = {}
    eff_rv, eff_rve = effective_rv(t)
    for k, tol in C.RV_TOLERANCES.items():  # primary velocity keeps the plain key names
        for vs, vt in C.VELOCITY_SCENARIOS.items():
            res["p_rv_" + k + _vsuffix(vs)] = P.rv_match_prob(eff_rv, eff_rve, tol, v_target=vt)
            res["p_rv_nofloor_" + k + _vsuffix(vs)] = P.rv_match_prob(eff_rv, eff_rve, tol, v_target=vt, floor=0.0)
    res["_variants_full"] = not variant_rv_only
    res["rv_class"] = rv_classes(t)
    plx, eplx = corrected_parallax(t, parallax)
    ok = np.isfinite(plx) & np.isfinite(eplx)
    for w in C.REACTION_WINDOWS_YR:
        res[f"p_ell_any_w{w:g}"] = np.full(n, np.nan)
        if variants:
            res[f"p_ell_indep_w{w:g}"] = np.full(n, np.nan)
            for tr in C.PARALLAX_TREATMENTS:
                if tr != parallax:
                    res[f"p_ell_any_w{w:g}__plx_{tr}"] = np.full(n, np.nan)
            for s_ in (C.PARALLAX_COMMON_SHIFT_MAS, -C.PARALLAX_COMMON_SHIFT_MAS):
                res[f"p_ell_any_w{w:g}__{_cm_tag(s_)}"] = np.full(n, np.nan)
            res[f"p_ell_any_w{w:g}__altev"] = np.full(n, np.nan)
            for tag in ("plx_infl_lo", "plx_infl_mid", "plx_infl_hi",
                        "plx_horn_p", "plx_horn_m", "plx_grad_ra", "plx_grad_dec"):
                res[f"p_ell_any_w{w:g}__{tag}"] = np.full(n, np.nan)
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
            post = P.DistancePosterior(plx[ii], eplx[ii], zp=0.0)
            d_med[ii] = post.median()
            for i_ev, ev in enumerate(C.EVENTS):
                for w in C.REACTION_WINDOWS_YR:
                    p, tc = P.ellipsoid_match_prob_exact(sc, post, ev, w, n_ev=n_mc,
                                                         rng=np.random.default_rng(seed + 7 + i_ev))
                    res[f"p_ell_{ev['name']}_w{w:g}"][ii] = p
                res[f"tcross_{ev['name']}"][ii] = tc
            # one shared stellar distance for all six events (union, not a product of marginals)
            for w in C.REACTION_WINDOWS_YR:
                res[f"p_ell_any_w{w:g}"][ii] = P.ellipsoid_union_prob(sc, post, C.EVENTS, w, n_ev=n_mc,
                                                                     seed=seed + 7)
            if variants:
                # variant unions: full set, or RV-finite subset only (joint statistic identical)
                jj = ii[np.isfinite(eff_rv[ii])] if variant_rv_only else ii
                scj = SkyCoord(np.asarray(t["ra"])[jj] * u.deg, np.asarray(t["dec"])[jj] * u.deg) \
                    if variant_rv_only else sc

                def _union(post_j, events, w):
                    return P.ellipsoid_union_prob(scj, post_j, events, w, n_ev=n_mc, seed=seed + 7)

                for tr in C.PARALLAX_TREATMENTS:
                    if tr == parallax:
                        continue
                    pj, ej = corrected_parallax(t[jj] if variant_rv_only else t[ii], tr)
                    post2 = P.DistancePosterior(pj, ej, zp=0.0)
                    for w in C.REACTION_WINDOWS_YR:
                        res[f"p_ell_any_w{w:g}__plx_{tr}"][jj] = _union(post2, C.EVENTS, w)
                # common-mode (field-coherent) parallax shifts on the primary treatment
                pj, ej = corrected_parallax(t[jj] if variant_rv_only else t[ii], parallax)
                for s_ in (C.PARALLAX_COMMON_SHIFT_MAS, -C.PARALLAX_COMMON_SHIFT_MAS):
                    post2 = P.DistancePosterior(pj + s_, ej, zp=0.0)
                    for w in C.REACTION_WINDOWS_YR:
                        res[f"p_ell_any_w{w:g}__{_cm_tag(s_)}"][jj] = _union(post2, C.EVENTS, w)
                # alternative supernova constants, same posterior and seeds as the primary union
                post2 = P.DistancePosterior(pj, ej, zp=0.0)
                for w in C.REACTION_WINDOWS_YR:
                    res[f"p_ell_any_w{w:g}__altev"][jj] = _union(post2, C.events_variant("alt"), w)
                # multiplicative parallaxError inflation (DR4 Sect. 7.4 range 1.05-1.3)
                for tag, f_ in zip(("plx_infl_lo", "plx_infl_mid", "plx_infl_hi"),
                                   C.PARALLAX_INFLATION_FACTORS):
                    post2 = P.DistancePosterior(pj, ej * f_, zp=0.0)
                    for w in C.REACTION_WINDOWS_YR:
                        res[f"p_ell_any_w{w:g}__{tag}"][jj] = _union(post2, C.EVENTS, w)
                # spatially varying residual parallax systematics (labelled sensitivities):
                # horn-differential steps and linear RA/Dec ramps reaching +/-edge at the
                # field extremes (normalised by this field's own spans, wrap-safe).
                A = C.PARALLAX_GRADIENT_EDGE_MAS
                ra_j = np.asarray(t["ra"])[jj].astype(float)
                dec_j = np.asarray(t["dec"])[jj].astype(float)
                ra_all = np.asarray(t["ra"])[idx].astype(float)
                dec_all = np.asarray(t["dec"])[idx].astype(float)
                ra_ref = ra_all[0] if ra_all.size else 0.0
                ra_un = ra_ref + ((ra_all - ra_ref + 180) % 360 - 180)
                ra_mid, ra_half = 0.5 * (ra_un.min() + ra_un.max()), max(0.5 * (ra_un.max() - ra_un.min()), 1e-9)
                dec_mid, dec_half = 0.5 * (dec_all.min() + dec_all.max()), max(0.5 * (dec_all.max() - dec_all.min()), 1e-9)
                ra_off = ((ra_j - ra_mid + 180) % 360 - 180) / ra_half
                dec_off = (dec_j - dec_mid) / dec_half
                horn_pos = np.asarray(t["horn"])[jj] == "pos" if "horn" in t.colnames else np.ones(jj.size, bool)
                shifts = {
                    "plx_horn_p": np.where(horn_pos, A, -A),
                    "plx_horn_m": np.where(horn_pos, -A, A),
                    "plx_grad_ra": A * np.clip(ra_off, -1, 1),
                    "plx_grad_dec": A * np.clip(dec_off, -1, 1),
                }
                for tag, sh in shifts.items():
                    post2 = P.DistancePosterior(pj + sh, ej, zp=0.0)
                    for w in C.REACTION_WINDOWS_YR:
                        res[f"p_ell_any_w{w:g}__{tag}"][jj] = _union(post2, C.EVENTS, w)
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
        indep = np.where(ok, 1 - np.prod(1 - ps, axis=0), np.nan)
        if method != "exact":  # the Monte Carlo cross-check keeps the earlier approximation
            res[f"p_ell_any_w{w:g}"] = indep
        if variants:
            res[f"p_ell_indep_w{w:g}"] = indep
    for k, f in C.FLUX_SCENARIOS_JY.items():
        res[f"eirp_min_W_{k}"] = P.min_eirp_w(d_med, f)
    return res


def field_summary(t: Table, probs: dict, weights: dict[str, np.ndarray]) -> dict:
    """Expected numbers of matching stars, per membership scheme. Horns are already merged."""
    w_primary = f"w{C.PRIMARY_REACTION_WINDOW_YR:g}"
    _erv, _erve = effective_rv(t)  # usable RV = finite effective velocity AND uncertainty
    has_rv = np.isfinite(_erv) & np.isfinite(_erve)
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
        # no-floor sensitivity (primary velocity): catalogue RV errors without the 0.5 km/s floor
        pr_nf = np.nan_to_num(probs["p_rv_nofloor_barycentre_corrected"])
        s["E_rv_barycentre_corrected__nofloor"] = float((m * pr_nf).sum())
        for w in C.REACTION_WINDOWS_YR:
            pe = np.nan_to_num(probs[f"p_ell_any_w{w:g}"])
            s[f"E_joint_barycentre_corrected_w{w:g}__nofloor"] = float((m * pr_nf * pe).sum())
            s[f"max_joint_barycentre_corrected_w{w:g}__nofloor"] = float((m * pr_nf * pe).max()) if len(m) else 0.0
        # radial-velocity classes, and the joint test without probable unresolved binaries
        cls = np.asarray(probs["rv_class"])
        for c_, nm in ((1, "single"), (2, "systemic"), (3, "rv_variable")):
            s[f"n_eff_rv_{nm}"] = float(m[cls == c_].sum())
        clean = cls != 3
        pr = np.nan_to_num(probs["p_rv_barycentre_corrected"]) * clean
        s["E_rv_barycentre_corrected__rvclean"] = float((m * pr).sum())
        for w in C.REACTION_WINDOWS_YR:
            pe = np.nan_to_num(probs[f"p_ell_any_w{w:g}"])
            s[f"E_joint_barycentre_corrected_w{w:g}__rvclean"] = float((m * pr * pe).sum())
            s[f"max_joint_barycentre_corrected_w{w:g}__rvclean"] = float((m * pr * pe).max()) if len(m) else 0.0
            # sensitivity variants: parallax treatments, independent-events union, common-mode
            # shifts, alternative supernova constants. Joint/max are exact also when the variant
            # unions were computed on RV stars only (non-RV stars contribute zero to them);
            # the timing-only E_ell variant is emitted only for full computations.
            pr0 = np.nan_to_num(probs["p_rv_barycentre_corrected"])
            vkeys = [k_ for k_ in probs if k_.startswith(f"p_ell_any_w{w:g}__")] + \
                    ([f"p_ell_indep_w{w:g}"] if f"p_ell_indep_w{w:g}" in probs else [])
            for key in vkeys:
                tag = key.split("__")[1] if "__" in key else "indep"
                pv = np.nan_to_num(probs[key])
                if probs.get("_variants_full", True):
                    s[f"E_ell_w{w:g}__{tag}"] = float((m * pv).sum())
                s[f"E_joint_barycentre_corrected_w{w:g}__{tag}"] = float((m * pr0 * pv).sum())
                s[f"max_joint_barycentre_corrected_w{w:g}__{tag}"] = float((m * pr0 * pv).max()) if len(m) else 0.0
        s["primary_window"] = w_primary
        out[scheme] = s
    return out


def analyse(horn_tables: dict[str, Table], centres_by_scheme: dict[str, dict[str, tuple[SkyCoord, str, float]]],
            n_mc: int = 512, method: str = "exact", variants: bool = False,
            variant_rv_only: bool = False) -> tuple[Table, dict]:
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
    _sids = np.asarray(t["source_id"]).astype(np.int64)
    if len(np.unique(_sids)) != len(_sids):
        raise ValueError("duplicate source_id after merging horn tables")
    # a star can fall in both query boxes only if boxes overlap (they do not); keep unique ids anyway
    probs = star_probabilities(t, n_mc=n_mc, method=method, variants=variants,
                               variant_rv_only=variant_rv_only)
    for k, v in probs.items():
        if not k.startswith("_"):  # bookkeeping flags are not star columns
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
