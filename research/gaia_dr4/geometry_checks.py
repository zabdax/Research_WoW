"""Size of geometric effects the ellipsoid calculation neglects (review: stellar motion, event positions).

The ellipsoid uses each star's catalogue distance and direction at the Gaia DR4 reference epoch.
A sender emitted at t_emit = t_arrival - d/c and saw its event earlier still, so between then and
the catalogue epoch the star moved radially by v_r * dt and tangentially by mu * dt. Both shift the
light-travel delay tau. This module computes those shifts for every beam star with a radial velocity
and compares them with the spread of tau caused by the event-distance uncertainty, which the analysis
already integrates over. It also reports the delay change per arcminute of event position, the scale
for any offset between a remnant's catalogued centre and the explosion direction.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from astropy.coordinates import SkyCoord
import astropy.units as u

from . import config as C
from . import physics as P
from . import joint as J

KMS_TO_KPC_PER_YR = 1.0 / 977792.22  # 1 km/s = 1.0227e-3 pc/yr


def _ddelay(d, D, c):
    """Partial derivatives of tau (yr) with respect to d (kpc), D (kpc) and theta (rad)."""
    r = np.sqrt(D ** 2 + d ** 2 - 2 * D * d * c)
    s = np.sqrt(np.clip(1 - c ** 2, 0, 1))
    dtau_dd = (1 + (d - D * c) / r) * P.LY_PER_KPC
    dtau_dD = ((D - d * c) / r - 1) * P.LY_PER_KPC
    dtau_dth = (D * d * s / r) * P.LY_PER_KPC
    return dtau_dd, dtau_dD, dtau_dth


def run(stars_csv: str, out_dir: str, ref_epoch: float = 2017.5, min_weight: float = 0.5) -> dict:
    t = J.load_csv(Path(stars_csv))
    m = np.asarray(t["m_beam"], float)
    rv = np.asarray(t["radial_velocity"], float)
    plx, eplx = J.corrected_parallax(t)
    sel = (m > min_weight) & np.isfinite(rv) & (plx / eplx > 5)
    d = 1.0 / plx[sel]
    vr = rv[sel]
    mu = np.hypot(np.asarray(t["pmra"], float)[sel], np.asarray(t["pmdec"], float)[sel])  # mas/yr
    star = SkyCoord(np.asarray(t["ra"], float)[sel] * u.deg, np.asarray(t["dec"], float)[sel] * u.deg)
    t_emit = C.EVENT_YEAR - d * P.LY_PER_KPC
    dt = ref_epoch - t_emit                                    # yr between emission and catalogue epoch
    out = {"ref_epoch": ref_epoch, "n_stars": int(sel.sum()), "min_beam_weight": min_weight, "events": {}}
    for ev in C.EVENTS:
        evc = SkyCoord(ev["ra"], ev["dec"])
        c = np.cos(star.separation(evc).rad)
        dist = ev["dist"]
        if dist[0] == "uniform":
            D, sD = 0.5 * (dist[1] + dist[2]), (dist[2] - dist[1]) / np.sqrt(12)
        else:
            D, sD = dist[0], 0.5 * (dist[1] + dist[2])
        g_d, g_D, g_th = _ddelay(d, D, c)
        dtau_radial = np.abs(g_d * vr * KMS_TO_KPC_PER_YR * dt)
        dtau_tangential = np.abs(g_th * np.radians(mu / 3.6e6) * dt)   # upper bound: all motion along theta
        sig_tau_event = np.abs(g_D * sD)
        ratio = (dtau_radial + dtau_tangential) / np.maximum(sig_tau_event, 1e-12)
        out["events"][ev["name"]] = {
            "max_dtau_motion_yr": float(np.max(dtau_radial + dtau_tangential)),
            "median_dtau_motion_yr": float(np.median(dtau_radial + dtau_tangential)),
            "median_sigma_tau_from_event_distance_yr": float(np.median(sig_tau_event)),
            "max_ratio_motion_to_event_spread": float(np.max(ratio)),
            "max_dtau_per_arcmin_event_position_yr": float(np.max(g_th) * np.radians(1 / 60)),
        }
    v = list(out["events"].values())
    out["max_dtau_motion_yr"] = max(x["max_dtau_motion_yr"] for x in v)
    out["max_ratio_motion_to_event_spread"] = max(x["max_ratio_motion_to_event_spread"] for x in v)
    out["max_dtau_per_arcmin_yr"] = max(x["max_dtau_per_arcmin_event_position_yr"] for x in v)
    # Doppler convention: the signal velocity uses the radio definition c (f0 - f) / f0; Gaia RVs are
    # true velocities. The difference for the adopted signal velocity is v^2 / c to first order.
    v0 = C.VELOCITY_SCENARIOS[C.PRIMARY_VELOCITY]
    f_ratio = 1 - v0 / C.C_KMS                                     # f / f0 for the radio definition
    v_rel = C.C_KMS * (1 - f_ratio ** 2) / (1 + f_ratio ** 2)      # relativistic radial velocity
    out["doppler_convention_difference_kms"] = float(abs(v_rel - v0))
    J.write_json(out, Path(out_dir) / "geometry_checks.json")
    return out
