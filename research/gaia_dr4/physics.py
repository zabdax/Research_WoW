"""Physics for the joint Schelling test: frames, distances, SETI Ellipsoid, RV match, EIRP."""
from __future__ import annotations

import numpy as np
import astropy.units as u
from astropy.coordinates import EarthLocation, Galactocentric, SkyCoord
from astropy.time import Time
from scipy.stats import norm

from . import config as C

LY_PER_KPC = 3261.563777  # light-years per kpc (= light-travel years per kpc)
KPC_M = 3.0856775814913673e19
JY = 1e-26


# ---------------------------------------------------------------- frames ----
def frame_predictions(coord: SkyCoord, obstime: str = C.EVENT_UTC) -> dict[str, float]:
    """Heliocentric RV (km/s) at which an HI-line beacon tuned to each frame would arrive.

    A source at rest in frame F appears at v_helio = -(v_sun|F . n).
    """
    n_gal = np.array(coord.galactic.cartesian.xyz)  # unit vector, Galactic axes (x->GC, y->l=90)
    out = {}
    loc = EarthLocation(lat=C.BIG_EAR["lat_deg"] * u.deg, lon=C.BIG_EAR["lon_deg"] * u.deg,
                        height=C.BIG_EAR["height_m"] * u.m)
    vcorr = coord.radial_velocity_correction(kind="barycentric", obstime=Time(obstime, scale="utc"),
                                             location=loc).to(u.km / u.s).value
    out["earth_targeted_topocentric"] = -vcorr
    out["lsr_schoenrich2010"] = -float(np.dot([11.1, 12.24, 7.25], n_gal))
    gc = Galactocentric()
    out["galactic_rest_astropy_v4"] = -float(np.dot(gc.galcen_v_sun.d_xyz.to(u.km / u.s).value, n_gal))
    cmb = SkyCoord(l=264.021 * u.deg, b=48.253 * u.deg, frame="galactic")
    out["cmb_planck2018"] = -float(369.82 * np.dot(np.array(cmb.cartesian.xyz), n_gal))
    return out


def frame_table(coord: SkyCoord, v_obs: float = C.V_HELIO_OBS, v_err: float = C.V_HELIO_ERR) -> list[dict]:
    tol = float(np.hypot(v_err, C.CHANNEL_KMS / 2))
    rows = []
    for k, vp in frame_predictions(coord).items():
        rows.append({"frame": k, "v_pred_kms": vp, "obs_minus_pred_kms": v_obs - vp,
                     "tolerance_multiples": abs(v_obs - vp) / tol})
    return rows


# ------------------------------------------------------------- distances ----
_RGRID = np.geomspace(0.005, 40.0, 4000)  # kpc (used only for parallax S/N <= HIGH_SNR)
HIGH_SNR = 20.0


def sample_distances(parallax_mas, parallax_err_mas, n: int = C.N_MC, L: float = C.EDSD_L_KPC,
                     zp: float = C.PARALLAX_ZERO_POINT_MAS, rng=None) -> np.ndarray:
    """Draw distance samples (kpc) from the EDSD-prior posterior, shape (n_star, n)."""
    rng = np.random.default_rng(C.RNG_SEED) if rng is None else rng
    plx = np.atleast_1d(np.asarray(parallax_mas, float)) - zp
    sig = np.maximum(np.atleast_1d(np.asarray(parallax_err_mas, float)), 1e-4)
    out = np.empty((plx.size, n))
    # High-S/N parallaxes: the prior is flat across the likelihood width and the grid would be
    # coarser than the posterior (the nearby ellipsoid shells need ~0.1% distance precision).
    hi = (plx / sig) > HIGH_SNR
    if hi.any():
        z = rng.standard_normal((hi.sum(), n))
        out[hi] = 1.0 / (plx[hi, None] + sig[hi, None] * z)
    lo = ~hi
    if lo.any():
        r = _RGRID[None, :]
        logp = 2 * np.log(r) - r / L - 0.5 * ((plx[lo, None] - 1.0 / r) / sig[lo, None]) ** 2
        logp -= logp.max(axis=1, keepdims=True)
        w = np.exp(logp) * np.gradient(_RGRID)[None, :]
        cdf = np.cumsum(w, axis=1)
        cdf /= cdf[:, -1:]
        u_ = rng.random((lo.sum(), n))
        rows = np.empty_like(u_)
        for i in range(lo.sum()):
            rows[i] = np.interp(u_[i], cdf[i], _RGRID)
        out[lo] = rows
    return out


def sample_event_distance(dist, n: int, rng) -> np.ndarray:
    if dist[0] == "uniform":
        return rng.uniform(dist[1], dist[2], n)
    med, lo, hi = dist
    z = rng.standard_normal(n)
    return np.where(z < 0, med + z * lo, med + z * hi).clip(0.05)


# --------------------------------------------------------------- ellipsoid --
def ellipsoid_delay_years(d_kpc: np.ndarray, D_kpc: np.ndarray, cos_theta: np.ndarray) -> np.ndarray:
    """Extra light-travel time (yr) of the path event -> star -> Earth over event -> Earth."""
    path = d_kpc + np.sqrt(D_kpc ** 2 + d_kpc ** 2 - 2 * D_kpc * d_kpc * cos_theta)
    return (path - D_kpc) * LY_PER_KPC


def ellipsoid_match_prob(star: SkyCoord, d_samples: np.ndarray, event: dict, window_yr: float,
                         t_arrival: float = C.EVENT_YEAR, rng=None) -> tuple[np.ndarray, np.ndarray]:
    """P(signal from star synchronised to event arrives at t_arrival), and median crossing epoch.

    Signal reaches Earth at t_earth + delay + reaction, reaction in [0, window_yr].
    """
    rng = np.random.default_rng(C.RNG_SEED + 1) if rng is None else rng
    n = d_samples.shape[1]
    ev = SkyCoord(event["ra"], event["dec"])
    cos_t = np.cos(star.separation(ev).rad)[:, None]
    D = sample_event_distance(event["dist"], n, rng)[None, :]
    t_e = event["t_earth"] + event["t_err"] * rng.standard_normal(n)[None, :]
    t_cross = t_e + ellipsoid_delay_years(d_samples, D, cos_t)
    lag = t_arrival - t_cross
    p = np.mean((lag >= 0) & (lag <= window_yr), axis=1)
    return p, np.median(t_cross, axis=1)


# ------------------------------------------------------------------ RV ------
def rv_match_prob(rv, rv_err, tol: float, v_target: float = C.V_HELIO_OBS) -> np.ndarray:
    """P(|RV_true - v_target| <= tol) for Gaussian RV errors; NaN where no RV."""
    rv = np.asarray(rv, float)
    s = np.maximum(np.asarray(rv_err, float), 0.5)
    p = norm.cdf((v_target + tol - rv) / s) - norm.cdf((v_target - tol - rv) / s)
    return np.where(np.isfinite(rv), p, np.nan)


# ---------------------------------------------------------------- EIRP ------
def min_eirp_w(d_kpc, flux_jy: float, bandwidth_hz: float = C.BANDWIDTH_HZ) -> np.ndarray:
    """Minimum isotropic-equivalent power (W) to give flux_jy over bandwidth at distance d."""
    d_m = np.asarray(d_kpc, float) * KPC_M
    return 4 * np.pi * d_m ** 2 * flux_jy * JY * bandwidth_hz
