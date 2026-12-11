"""Anomaly layers for the Wow! field and control fields, built only from published catalogue
products and published selection criteria (no thresholds invented here).

Layers (each reported as beam-weighted counts, then compared against the control fields):
  1. Gaia DR4 exoplanet candidates (gaiadr4.gaia_exoplanet_candidates), matched by source_id.
  2. Gaia DR4 non-single-star solutions: two-body orbits (gaiadr4.nss_two_body_orbit) and
     astrometric accelerations (gaiadr4.nss_acceleration_astro).
  3. Astrometric binarity indicator RUWE > 1.4 (threshold used by Lindegren et al. 2018/2021 and
     adopted by Suazo et al. 2024, Project Hephaistos II, Sec. 2.5.3).
  4. Gaia DR4 photometric variability flag (phot_variable_flag == 'VARIABLE').
  5. Mid-infrared pre-selection of Project Hephaistos II (Suazo et al. 2024, MNRAS 531, 695),
     reproduced on Gaia DR3 + AllWISE as in that paper: parallax > 10/3 mas (within 300 pc),
     W3 and W4 SNR > 3.5 (Sec. 2.6; SNR = 1.0857 / sigma_mag), AllWISE ext_flag == 0 (Sec. 2.5.4),
     RUWE < 1.4 (Sec. 2.5.3), classprob_dsc_combmod_star > 0.9 (Sec. 2.5.5). The paper's later
     stages (Dyson-sphere SED model fit, neural-network image classifier, H-alpha and variability
     cuts, visual inspection) depend on unpublished models and are NOT reproduced; the count is
     "stars that would enter the Hephaistos model-fitting stage".
"""
from __future__ import annotations

import numpy as np
from astropy.coordinates import SkyCoord
from astropy.table import Table

from . import config as C
from .fields import in_box, membership_weight

HEPH = {"max_dist_pc": 300.0, "snr_min": 3.5, "ruwe_max": 1.4, "star_prob_min": 0.9}
RUWE_BINARY = 1.4
SNR_PER_MAG_ERR = 1.0857  # 2.5 / ln 10: sigma_mag = 1.0857 / SNR


def _circle(centre: SkyCoord) -> str:
    r = float(np.hypot(C.QUERY_HALF_RA_ARCMIN, C.QUERY_HALF_DEC_ARCMIN)) / 60 * 1.01
    return f"CIRCLE('ICRS', {centre.ra.deg:.6f}, {centre.dec.deg:.6f}, {r:.6f})"


EXOPLANET_TABLE_ADQL = ("SELECT source_id, gaia_candidate_id, gaia_confirmed_id, known_system, origin, "
                        "solution_type FROM gaiadr4.gaia_exoplanet_candidates")


def nss_adql(centre: SkyCoord, table: str) -> str:
    return (f"SELECT n.source_id, n.solution_type, g.ra, g.dec FROM gaiadr4.{table} AS n "
            f"JOIN gaiadr4.gaia_source AS g ON g.source_id = n.source_id "
            f"WHERE 1=CONTAINS(POINT('ICRS', g.ra, g.dec), {_circle(centre)})")


def ir_star_adql(centre: SkyCoord) -> str:
    """Step 1: Gaia DR3 stars within 300 pc in the field (spatial index, fast)."""
    plx_min = 1000.0 / HEPH["max_dist_pc"]
    return ("SELECT source_id, ra, dec, parallax, parallax_error, ruwe, classprob_dsc_combmod_star, "
            "phot_g_mean_mag, bp_rp FROM gaiadr3.gaia_source "
            f"WHERE 1=CONTAINS(POINT('ICRS', ra, dec), {_circle(centre)}) AND parallax > {plx_min:.6f}")


def ir_wise_adql(source_ids) -> str:
    """Step 2: AllWISE photometry of those stars via the Gaia DR3 best-neighbour table.

    (A single three-table join with the spatial constraint is cancelled by the ESA server after
    ~60 s, so the cross-match is done by source_id on the small step-1 list.)"""
    ids = ",".join(str(int(x)) for x in source_ids)
    return ("SELECT x.source_id, a.w1mpro, a.w2mpro, a.w3mpro, a.w3mpro_error, a.w4mpro, a.w4mpro_error, "
            "a.ext_flag, a.ph_qual, a.designation FROM gaiadr3.allwise_best_neighbour AS x "
            "JOIN gaiadr1.allwise_original_valid AS a ON a.allwise_oid = x.allwise_oid "
            f"WHERE x.source_id IN ({ids})")


def ir_query(centre: SkyCoord, out_csv, run_query) -> "Path":
    """Two-step Gaia DR3 + AllWISE query; writes the merged table to out_csv."""
    from pathlib import Path
    from astropy.table import join
    out_csv = Path(out_csv)
    stars_p = run_query(ir_star_adql(centre), out_csv.with_name(out_csv.stem + "_stars.csv"))
    stars = Table.read(str(stars_p), format="ascii.csv")
    if len(stars):
        wise_p = run_query(ir_wise_adql(stars["source_id"]), out_csv.with_name(out_csv.stem + "_wise.csv"))
        wise = Table.read(str(wise_p), format="ascii.csv")
        merged = join(stars, wise, keys="source_id", join_type="inner") if len(wise) else stars[:0]
    else:
        merged = stars
    merged.write(str(out_csv), format="ascii.csv", overwrite=True)
    return out_csv


def hephaistos_preselect(ir: Table) -> np.ndarray:
    f = lambda c: np.asarray(ir[c], float)
    snr3 = SNR_PER_MAG_ERR / f("w3mpro_error")
    snr4 = SNR_PER_MAG_ERR / f("w4mpro_error")
    return ((f("parallax") > 1000.0 / HEPH["max_dist_pc"]) & (snr3 > HEPH["snr_min"]) & (snr4 > HEPH["snr_min"])
            & (f("ext_flag") == 0) & (f("ruwe") < HEPH["ruwe_max"])
            & (f("classprob_dsc_combmod_star") > HEPH["star_prob_min"]))


def _weights(t: Table, centres: dict, query_centres: dict, scheme: dict) -> np.ndarray:
    """Membership weight per row, after restricting to each horn's query box."""
    w = np.zeros(len(t))
    ra, dec = np.asarray(t["ra"], float), np.asarray(t["dec"], float)
    for h, (centre, kind, err) in scheme.items():
        inbox = in_box(ra, dec, query_centres[h])
        w = np.maximum(w, membership_weight(ra, dec, centre, kind, err) * inbox)
    return w


def anomaly_summary(stars: Table, nss: dict[str, Table], ir: Table, exo_ids: set[int],
                    schemes: dict, query_centres: dict) -> tuple[dict, dict]:
    """Beam-weighted anomaly counts per membership scheme, plus the flagged objects."""
    out, flagged = {}, {}
    sid = np.asarray(stars["source_id"]).astype(np.int64)
    is_exo = np.isin(sid, np.fromiter(exo_ids, np.int64)) if exo_ids else np.zeros(len(stars), bool)
    ruwe = np.asarray(stars["ruwe"], float)
    var = np.array([str(v).strip().upper() == "VARIABLE" for v in stars["phot_variable_flag"]])
    heph = hephaistos_preselect(ir) if len(ir) else np.zeros(0, bool)
    for name, scheme in schemes.items():
        m = np.asarray(stars["m_" + name], float)
        s = {"E_exoplanet_candidates": float(m[is_exo].sum()),
             "E_ruwe_gt_1p4": float(m[np.nan_to_num(ruwe) > RUWE_BINARY].sum()),
             "E_variable": float(m[var].sum()),
             "n_eff": float(m.sum())}
        for tab, tt in nss.items():
            s[f"E_{tab}"] = float(_weights(tt, None, query_centres, scheme).sum()) if len(tt) else 0.0
        wir = _weights(ir, None, query_centres, scheme) if len(ir) else np.zeros(0)
        s["E_ir_within_300pc"] = float(wir.sum())
        s["E_hephaistos_preselected"] = float(wir[heph].sum()) if len(ir) else 0.0
        out[name] = s
    flagged["exoplanet_candidates"] = [int(x) for x in sid[is_exo]]
    flagged["hephaistos_preselected_dr3"] = [int(x) for x in np.asarray(ir["source_id"])[heph]] if len(ir) else []
    return out, flagged
