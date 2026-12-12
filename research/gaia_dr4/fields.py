"""Horn geometry, query regions, membership weights and control-field generation."""
from __future__ import annotations

import numpy as np
import astropy.units as u
from astropy.coordinates import SkyCoord

from . import config as C

COLUMNS = ("source_id, ra, dec, l, b, parallax, parallax_error, parallax_over_error, pmra, pmdec, "
           "ruwe, phot_g_mean_mag, bp_rp, radial_velocity, radial_velocity_error, rv_nb_transits, "
           "distance_gspphot, teff, logg, mh, ag, phot_variable_flag, classprob_dsc_combmod_star, "
           "tentative_parallax_bias, radial_velocity_origin, has_systemic_rv, rv_renormalised_gof")
# from gaiadr4.all_source_rvs (left join): the constancy test used for RV-variable stars, and
# the explicit systemic velocity (used wherever has_systemic_rv; see joint.effective_rv)
RVS_COLUMNS = ("rv_chisq_pvalue", "radial_velocity_sys", "radial_velocity_sys_error")


def horn_centres(version: str = C.PRIMARY_LOCALISATION) -> dict[str, SkyCoord]:
    v = C.LOCALISATIONS[version]
    return {h: SkyCoord(v[h], C.DEC_CENTRE) for h in ("pos", "neg")}


def query_centres() -> dict[str, SkyCoord]:
    """Per horn, the mean position of all localisation versions."""
    out = {}
    for h in ("pos", "neg"):
        cs = SkyCoord([C.LOCALISATIONS[k][h] for k in C.LOCALISATIONS], [C.DEC_CENTRE] * len(C.LOCALISATIONS))
        out[h] = SkyCoord(np.mean(cs.ra.deg) * u.deg, cs.dec[0])
    return out


def box_adql(centre: SkyCoord, table: str = "gaiadr4.gaia_source",
             half_ra_arcmin: float = C.QUERY_HALF_RA_ARCMIN,
             half_dec_arcmin: float = C.QUERY_HALF_DEC_ARCMIN) -> str:
    """ADQL for every source in a circle circumscribing the RA/Dec box.

    The ESA server rewrites BOX into a plain RA/Dec range scan (no spatial index), which is
    aborted under load; CIRCLE uses the index. The box cut is applied locally (in_box).
    """
    r = float(np.hypot(half_ra_arcmin, half_dec_arcmin)) / 60 * 1.01
    cols = ", ".join("g." + c.strip() for c in COLUMNS.split(",")) + ", " + ", ".join("r." + c for c in RVS_COLUMNS)
    return (f"SELECT {cols} FROM {table} AS g LEFT JOIN gaiadr4.all_source_rvs AS r "
            f"ON g.source_id = r.source_id WHERE 1=CONTAINS(POINT('ICRS', g.ra, g.dec), "
            f"CIRCLE('ICRS', {centre.ra.deg:.6f}, {centre.dec.deg:.6f}, {r:.6f}))")


def in_box(ra_deg, dec_deg, centre: SkyCoord, half_ra_arcmin: float = C.QUERY_HALF_RA_ARCMIN,
           half_dec_arcmin: float = C.QUERY_HALF_DEC_ARCMIN) -> np.ndarray:
    dra = ((np.asarray(ra_deg, float) - centre.ra.deg + 180) % 360 - 180) * np.cos(centre.dec.rad) * 60
    ddec = (np.asarray(dec_deg, float) - centre.dec.deg) * 60
    return (np.abs(dra) <= half_ra_arcmin) & (np.abs(ddec) <= half_dec_arcmin)


def membership_weight(ra_deg, dec_deg, centre: SkyCoord, kind: str, ra_err_s: float) -> np.ndarray:
    """Weight in [0,1] that a star lies where the signal was localised.

    kind='loc'  : Gaussian in RA with the stated localisation error, top-hat in Dec (+/-20').
    kind='beam' : Gaussian in RA with the Big Ear beam (FWHM 8'), top-hat in Dec (conservative).
    kind='beam_gdec': Gaussian in RA (FWHM 8') and Gaussian in Dec (FWHM 40'), a sensitivity variant;
                  no measured two-dimensional Big Ear pattern is published.
    """
    ra = np.asarray(ra_deg, float)
    dec = np.asarray(dec_deg, float)
    dra = ((ra - centre.ra.deg + 180) % 360 - 180) * np.cos(np.radians(dec)) * 60  # arcmin on sky
    ddec = (dec - centre.dec.deg) * 60
    if kind == "loc":
        sig = ra_err_s * 15 * np.cos(centre.dec.rad) / 60  # arcmin
    elif kind in ("beam", "beam_gdec"):
        sig = C.BEAM_FWHM_RA_ARCMIN / 2.3548
    else:
        raise ValueError(kind)
    if kind == "beam_gdec":
        return np.exp(-0.5 * (dra / sig) ** 2 - 0.5 * (ddec / (C.BEAM_FWHM_DEC_ARCMIN / 2.3548)) ** 2)
    return np.exp(-0.5 * (dra / sig) ** 2) * (np.abs(ddec) <= C.DEC_HALF_WIDTH_ARCMIN)


def wow_centre() -> SkyCoord:
    h = horn_centres()
    return SkyCoord((h["pos"].ra + h["neg"].ra) / 2, h["pos"].dec)


def control_fields(n: int | None = None, seed: int | None = None) -> list[dict]:
    """Deterministic control fields: same horn-pair geometry, moved to other sky positions
    in the same Galactic latitude band, at least min_sep from the Wow! field."""
    spec = C.CONTROL
    n = spec["n_fields"] if n is None else n
    rng = np.random.default_rng(spec["seed"] if seed is None else seed)
    wow = wow_centre()
    h = horn_centres()
    half_sep_deg = (h["neg"].ra.deg - h["pos"].ra.deg) / 2  # coordinate degrees at Wow! dec
    half_sep_sky = half_sep_deg * np.cos(wow.dec.rad)
    out = []
    while len(out) < n:
        l = rng.uniform(*spec["l_range"]) % 360
        b = rng.uniform(*spec["b_range"])
        c = SkyCoord(l=l * u.deg, b=b * u.deg, frame="galactic").icrs
        if c.separation(wow).deg < spec["min_sep_from_wow_deg"]:
            continue
        dra = half_sep_sky / np.cos(c.dec.rad)
        pos = SkyCoord((c.ra.deg - dra) * u.deg, c.dec)
        neg = SkyCoord((c.ra.deg + dra) * u.deg, c.dec)
        out.append({"id": f"ctl{len(out):04d}", "l": l, "b": b, "pos": pos, "neg": neg})
    return out
