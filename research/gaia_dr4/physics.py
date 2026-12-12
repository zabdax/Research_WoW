"""Physics for the joint Schelling test: frames, distances, SETI Ellipsoid, RV match, EIRP."""
from __future__ import annotations

import numpy as np
import astropy.units as u
from astropy.coordinates import EarthLocation, SkyCoord
from astropy.time import Time
from scipy.stats import norm

from . import config as C

LY_PER_KPC = 3261.563777  # light-years per kpc (= light-travel years per kpc)
KPC_M = 3.0856775814913673e19
JY = 1e-26

# Solar velocities as explicit constants (U toward GC, V toward l=90, W toward NGP), km/s.
# Hard-coded so results never depend on an astropy version's defaults (astropy 8 changed the
# type of Galactocentric.galcen_v_sun and may change its default parameter set).
V_SUN_LSR_KMS = np.array([11.1, 12.24, 7.25])        # Schoenrich, Binney & Dehnen 2010
V_SUN_GALCEN_KMS = np.array([12.9, 245.6, 7.78])     # astropy "v4.0" Galactocentric defaults:
                                                      # Drimmel & Poggio 2018; Reid & Brunthaler 2004;
                                                      # GRAVITY Collaboration 2018 (R0 = 8.122 kpc)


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
    # A beacon pre-corrected to arrive at the rest frequency at Big Ear has v_topo = 0, and
    # v_helio = v_topo + vcorr (the same convention as lo_frame.wow_velocity), so v_pred = +vcorr.
    out["earth_targeted_topocentric"] = vcorr
    out["lsr_schoenrich2010"] = -float(np.dot(V_SUN_LSR_KMS, n_gal))
    out["galactic_rest_astropy_v4"] = -float(np.dot(V_SUN_GALCEN_KMS, n_gal))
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


class DistancePosterior:
    """Exact distance CDF per star (no sampling).

    High-S/N parallaxes: F(d) = Phi((plx - 1/d) / sigma), the same model the sampler uses.
    Lower S/N: EDSD-prior posterior tabulated on _RGRID.
    """

    def __init__(self, parallax_mas, parallax_err_mas, L: float = C.EDSD_L_KPC,
                 zp: float = C.PARALLAX_ZERO_POINT_MAS):
        self.plx = np.atleast_1d(np.asarray(parallax_mas, float)) - zp
        self.sig = np.maximum(np.atleast_1d(np.asarray(parallax_err_mas, float)), 1e-4)
        self.hi = (self.plx / self.sig) > HIGH_SNR
        lo = np.flatnonzero(~self.hi)
        self.lo_idx = lo
        if lo.size:
            r = _RGRID[None, :]
            logp = 2 * np.log(r) - r / L - 0.5 * ((self.plx[lo, None] - 1.0 / r) / self.sig[lo, None]) ** 2
            logp -= logp.max(axis=1, keepdims=True)
            cdf = np.cumsum(np.exp(logp) * np.gradient(_RGRID)[None, :], axis=1)
            self.cdf = cdf / cdf[:, -1:]

    def cdf_at(self, d_kpc: np.ndarray) -> np.ndarray:
        """CDF evaluated at d (shape n_star x k)."""
        d = np.asarray(d_kpc, float)
        out = np.empty_like(d)
        h = self.hi
        if h.any():
            with np.errstate(divide="ignore"):
                out[h] = norm.cdf((self.plx[h, None] - 1.0 / np.maximum(d[h], 1e-12)) / self.sig[h, None])
        for j, i in enumerate(self.lo_idx):
            out[i] = np.interp(d[i], _RGRID, self.cdf[j], left=0.0, right=1.0)
        return out

    def ppf(self, q: np.ndarray) -> np.ndarray:
        """Distance quantiles (shape n_star x len(q)) of each posterior."""
        q = np.asarray(q, float)
        out = np.empty((self.plx.size, q.size))
        h = self.hi
        if h.any():  # F(d) = Phi((plx - 1/d)/sig)  =>  1/d = plx - sig * Phi^-1(F)
            inv = self.plx[h, None] - self.sig[h, None] * norm.ppf(q)[None, :]
            out[h] = 1.0 / np.maximum(inv, 1e-9)
        for j, i in enumerate(self.lo_idx):
            out[i] = np.interp(q, self.cdf[j], _RGRID)
        return out

    def median(self) -> np.ndarray:
        med = np.empty(self.plx.size)
        med[self.hi] = 1.0 / self.plx[self.hi]
        for j, i in enumerate(self.lo_idx):
            med[i] = np.interp(0.5, self.cdf[j], _RGRID)
        return med


def ellipsoid_distance_for_delay(tau_yr, D_kpc, cos_theta):
    """Inverse of ellipsoid_delay_years: the star distance whose delay equals tau (closed form).

    From d + sqrt(D^2 + d^2 - 2 D d c) = D + tau  =>  d = (s^2 - D^2) / (2 (s - D c)),  s = D + tau.
    The delay is monotonic in d, so a delay interval maps to a distance interval.
    """
    s = D_kpc + np.asarray(tau_yr, float) / LY_PER_KPC
    return (s ** 2 - D_kpc ** 2) / (2 * (s - D_kpc * cos_theta))


def ellipsoid_match_prob_exact(star: SkyCoord, post: DistancePosterior, event: dict, window_yr: float,
                               t_arrival: float = C.EVENT_YEAR, n_ev: int = 512, rng=None):
    """Exact-in-distance version of ellipsoid_match_prob.

    For each draw of the event distance and date, the arrival condition 0 <= lag <= window is a
    delay interval, hence a distance interval [d_lo, d_hi]; P = F(d_hi) - F(d_lo). Only the
    event's own uncertainties are sampled (n_ev draws, shared by all stars).
    """
    rng = np.random.default_rng(C.RNG_SEED + 1) if rng is None else rng
    ev = SkyCoord(event["ra"], event["dec"])
    c = np.cos(star.separation(ev).rad)[:, None]
    D = sample_event_distance(event["dist"], n_ev, rng)[None, :]
    t_e = event["t_earth"] + event["t_err"] * rng.standard_normal(n_ev)[None, :]
    tau_hi = t_arrival - t_e                       # delay giving lag = 0
    tau_lo = np.maximum(tau_hi - window_yr, 0.0)   # delay giving lag = window
    valid = tau_hi > 0
    d_hi = ellipsoid_distance_for_delay(np.maximum(tau_hi, 0), D, c)
    d_lo = ellipsoid_distance_for_delay(tau_lo, D, c)
    d_hi, d_lo = np.broadcast_arrays(d_hi, d_lo)
    p = (post.cdf_at(d_hi) - post.cdf_at(d_lo)) * valid
    d_med = post.median()[:, None]
    t_cross_med = np.median(t_e) + ellipsoid_delay_years(d_med, np.median(D), c)[:, 0]
    return np.clip(p.mean(axis=1), 0, 1), t_cross_med


def ellipsoid_union_prob(star: SkyCoord, post: DistancePosterior, events: list[dict], window_yr: float,
                         t_arrival: float = C.EVENT_YEAR, n_ev: int = 512, seed: int = C.RNG_SEED + 7,
                         block: int = 100) -> np.ndarray:
    """P(the star matches at least one event | its parallax), with ONE shared stellar distance.

    P = int [1 - prod_i (1 - q_i(d))] p(d) dd,  q_i(d) = fraction of event-i draws (distance, date)
    whose arrival-window distance interval contains d. Event uncertainties are independent across
    events (different objects, independent measurements); the stellar distance is common to all.
    The integrand is a step function of d with breaks at the interval ends, so the integral is exact:
    sum over segments of (integrand on the segment) x (posterior mass of the segment).
    Event i uses the generator seed + i, as joint.star_probabilities does for the per-event
    probabilities, so the marginals of this calculation equal those probabilities.
    """
    n, k = len(star), len(events)
    los, his = [], []
    for i_ev, ev in enumerate(events):
        rng = np.random.default_rng(seed + i_ev)  # independent draws per event
        evc = SkyCoord(ev["ra"], ev["dec"])
        c = np.cos(star.separation(evc).rad)[:, None]
        D = sample_event_distance(ev["dist"], n_ev, rng)[None, :]
        t_e = ev["t_earth"] + ev["t_err"] * rng.standard_normal(n_ev)[None, :]
        tau_hi = t_arrival - t_e
        tau_lo = np.maximum(tau_hi - window_yr, 0.0)
        valid = np.broadcast_to(tau_hi > 0, (n, n_ev))
        d_hi = np.broadcast_to(ellipsoid_distance_for_delay(np.maximum(tau_hi, 0), D, c), (n, n_ev)).copy()
        d_lo = np.broadcast_to(ellipsoid_distance_for_delay(tau_lo, D, c), (n, n_ev)).copy()
        d_lo[~valid] = 0.0   # empty interval
        d_hi[~valid] = 0.0
        los.append(d_lo)
        his.append(d_hi)
    pts = np.concatenate(los + his, axis=1)                          # (n, 2 k n_ev)
    ev_id = np.tile(np.repeat(np.arange(k), n_ev), 2)
    sign = np.concatenate([np.ones(k * n_ev), -np.ones(k * n_ev)])
    order = np.argsort(pts, axis=1, kind="stable")
    pts_s = np.take_along_axis(pts, order, axis=1)
    F = post.cdf_at(pts_s)                                          # posterior CDF at every break
    out = np.empty(n)
    for b0 in range(0, n, block):
        sl = slice(b0, min(n, b0 + block))
        o = order[sl]
        inc = np.zeros(o.shape + (k,))
        rows = np.arange(o.shape[0])[:, None]
        np.add.at(inc, (rows, np.arange(o.shape[1])[None, :], ev_id[o]), sign[o])
        q = np.cumsum(inc, axis=1) / n_ev                           # coverage just after each break
        U = 1.0 - np.prod(1.0 - np.clip(q, 0, 1), axis=2)
        w = np.diff(F[sl], axis=1)
        out[sl] = np.sum(U[:, :-1] * w, axis=1)
    return np.clip(out, 0.0, 1.0)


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
def rv_match_prob(rv, rv_err, tol: float, v_target: float | None = None,
                  floor: float = C.RV_ERROR_FLOOR_KMS, sigma_sig: float = C.V_HELIO_ERR) -> np.ndarray:
    """P(|v_star_true - v_sig_true| <= tol | both velocity measurements), Gaussian model.

    Derivation (independent Gaussian measurements, flat priors on the two true velocities):
    v_star_obs ~ N(v_star_true, s_star^2) with s_star = max(rv_err, floor), and
    v_sig_obs (= v_target) ~ N(v_sig_true, sigma_sig^2). The difference of the true velocities
    given the observed difference D = rv - v_target is then N(D, s_star^2 + sigma_sig^2), so

        P = Phi((tol - D)/s) - Phi((-tol - D)/s),   s = sqrt(s_star^2 + sigma_sig^2).

    `tol` is the PHYSICAL acceptance half-width (config.RV_TOLERANCES: half a channel for the
    strict test), not a measurement uncertainty: each uncertainty enters exactly once, in the
    denominator. floor=0 uses the catalogue stellar errors as published (sigma_sig still
    applies). NaN where no RV.
    """
    v_target = C.V_HELIO_OBS if v_target is None else v_target
    rv = np.asarray(rv, float)
    s_star = np.maximum(np.asarray(rv_err, float), floor)
    s = np.hypot(s_star, sigma_sig)
    p = norm.cdf((v_target + tol - rv) / s) - norm.cdf((v_target - tol - rv) / s)
    return np.where(np.isfinite(rv) & np.isfinite(s_star), p, np.nan)


# ---------------------------------------------------------------- EIRP ------
def min_eirp_w(d_kpc, flux_jy: float, bandwidth_hz: float = C.BANDWIDTH_HZ) -> np.ndarray:
    """Minimum isotropic-equivalent power (W) to give flux_jy over bandwidth at distance d."""
    d_m = np.asarray(d_kpc, float) * KPC_M
    return 4 * np.pi * d_m ** 2 * flux_jy * JY * bandwidth_hz
