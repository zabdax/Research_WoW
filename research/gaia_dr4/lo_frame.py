"""Reconstruct the 1977 Ohio SETI second-LO tracking convention from the printout itself.

Méndez et al. 2025 (arXiv:2508.10657v1, Sec. 7) state that the printed 2nd-LO frequency was
continuously adjusted for the motion of Earth and the Sun relative to the Galactic Standard of
Rest, so a source at rest in that frame sits in the central channel. If that holds, the printed
value is

    f_2LO(t) = f_2LOc + f0 * v_obs(t).n(t) / c ,

with v_obs the observer's velocity relative to the tracking frame and n(t) the pointing. Big
Ear was a transit instrument, so n(t) drifts by ~4 deg over the 82 printed rows, and the slope
of f_2LO(t) depends strongly on the size and direction of the tracking vector. Each candidate
frame below is a published convention; the only fitted number is the zero point f_2LOc, which is
then compared with the value Méndez et al. report (120.1 MHz before 1977 Dec 13).

Inputs are read only from the Ohio-SETI repository (planetaryhablab/Ohio-SETI, v0a), copied in
research/sources/mendez_arecibo/repositories/Ohio-SETI/.
"""
from __future__ import annotations

import numpy as np
import astropy.units as u
from astropy.coordinates import EarthLocation, FK4, SkyCoord
from astropy.time import Time
from scipy.io import readsav

C_KMS = 299792.458
from pathlib import Path as _Path

# anchored to the repository root, so the file is found (or fetched once) from any working directory
SAV = str(_Path(__file__).resolve().parents[2] / "research/sources/mendez_arecibo/repositories/Ohio-SETI/oseti_19770815_220410.sav")


SAV_URL = ("https://raw.githubusercontent.com/planetaryhablab/Ohio-SETI/"
           "28624a1eaf955ced940db347684cee61c8e4fd61/oseti_19770815_220410.sav")
SAV_SHA256 = "122cca196f7bf89a056fe7f9ed0bf7292ee89edb4c8e0c551d0cc4295bcd4bed"


def ensure_sav(path: str = SAV) -> str:
    """Use the local copy, or fetch the file from the pinned upstream commit; verify SHA-256."""
    import hashlib
    import urllib.request
    from pathlib import Path
    p = Path(path)
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(SAV_URL, timeout=120) as r:
            p.write_bytes(r.read())
    digest = hashlib.sha256(p.read_bytes()).hexdigest()
    if digest != SAV_SHA256:
        raise RuntimeError(f"Ohio-SETI record checksum mismatch: {digest}")
    return str(p)


def load():
    s = readsav(ensure_sav())["oseti"][0]
    names = s.dtype.names
    get = lambda k: s[names.index(k)] if k in names else s[k]
    lon, lat = (float(x) for x in get("OBS_COORD"))
    return {
        "f0_mhz": float(get("OFREQ")),
        "lo_mhz": np.asarray(get("FREQ_PRINT"), float),
        "mjd_utc": np.asarray(get("MJD"), float),
        "ra1950_h": np.asarray(get("RA_1950_DEC"), float),
        "dec1950_d": np.asarray(get("DC_1950_DEC"), float),
        "ra_print": [x.decode() for x in get("RA_PRINT")],
        "location": EarthLocation(lon=lon * u.deg, lat=lat * u.deg),
        "obs_coord": (lon, lat),
    }


def _galactic_vector(speed_kms: float, l_deg: float, b_deg: float) -> np.ndarray:
    l, b = np.radians(l_deg), np.radians(b_deg)
    return speed_kms * np.array([np.cos(b) * np.cos(l), np.cos(b) * np.sin(l), np.sin(b)])


def _standard_solar_motion() -> np.ndarray:
    """Classical radio-astronomy standard solar motion: 20 km/s toward RA 18h, Dec +30 (B1900)."""
    apex = SkyCoord(ra=270 * u.deg, dec=30 * u.deg, frame=FK4(equinox="B1900")).galactic
    return _galactic_vector(20.0, apex.l.deg, apex.b.deg)


def candidate_frames() -> dict[str, tuple[np.ndarray, str]]:
    """Sun's velocity relative to each candidate tracking frame (Galactic U,V,W; km/s)."""
    ssm = _standard_solar_motion()
    rot = lambda theta: np.array([0.0, theta, 0.0])
    return {
        "barycentric_only": (np.zeros(3), "Earth motion only, no solar term"),
        "LSR_standard_20kms": (ssm, "standard solar motion 20 km/s to RA 18h Dec +30 (B1900)"),
        "LSR_Schoenrich2010": (np.array([11.1, 12.24, 7.25]), "Schoenrich, Binney & Dehnen 2010"),
        "GSR_IAU1964_250": (ssm + rot(250.0), "standard solar motion + IAU 1964 rotation 250 km/s"),
        "GSR_IAU1985_220": (ssm + rot(220.0), "standard solar motion + IAU 1985 rotation 220 km/s"),
        "GSR_modern_astropy_v4": (np.array([12.9, 245.6, 7.78]), "Drimmel & Poggio 2018 et al."),
    }


def observer_projection(d, v_sun_gal: np.ndarray) -> np.ndarray:
    """v_obs . n (km/s, positive toward the pointing) for every printout row."""
    t = Time(d["mjd_utc"], format="mjd", scale="utc")
    point = SkyCoord(ra=d["ra1950_h"] * 15 * u.deg, dec=d["dec1950_d"] * u.deg,
                     frame=FK4(equinox="B1950", obstime=t))
    icrs = point.icrs
    earth = icrs.radial_velocity_correction(kind="barycentric", obstime=t,
                                            location=d["location"]).to(u.km / u.s).value
    n_gal = np.array(icrs.galactic.cartesian.xyz).T
    return earth + n_gal @ v_sun_gal


def fit_all(exclude_outliers: bool = True, sigma_quant_khz: float = 1 / np.sqrt(12)) -> dict:
    d = load()
    lo = d["lo_mhz"]
    keep = np.ones(lo.size, bool)
    if exclude_outliers:
        # a single printed value that breaks a monotonic run by > 3 kHz is a transcription/print
        # glitch (row 14, 22:06:49: 120.162 between 120.167 and 120.168)
        med = np.convolve(lo, np.ones(3) / 3, mode="same")
        keep = np.abs(lo - med) < 0.003
        keep[[0, -1]] = True
    out = {"n_rows": int(lo.size), "n_used": int(keep.sum()), "excluded_rows": np.flatnonzero(~keep).tolist(),
           "obs_coord_lon_lat": d["obs_coord"], "frames": {}}
    for name, (v, desc) in candidate_frames().items():
        proj = observer_projection(d, v)
        model_shape = d["f0_mhz"] * proj / C_KMS            # MHz, before zero point
        f2loc = float(np.mean(lo[keep] - model_shape[keep]))  # least-squares zero point
        resid_khz = (lo - (f2loc + model_shape)) * 1e3
        rms = float(np.sqrt(np.mean(resid_khz[keep] ** 2)))
        # slope test: fitted vs printed drift (kHz per printed hour)
        hrs = (d["mjd_utc"] - d["mjd_utc"][0]) * 24
        slope_obs = float(np.polyfit(hrs[keep], lo[keep] * 1e3, 1)[0])
        slope_mod = float(np.polyfit(hrs[keep], model_shape[keep] * 1e3, 1)[0])
        out["frames"][name] = {"description": desc, "v_sun_gal_kms": v.round(3).tolist(),
                               "fitted_f2LOc_mhz": f2loc, "rms_resid_khz": rms,
                               "chi2_per_dof_quantisation": float(np.sum((resid_khz[keep] / sigma_quant_khz) ** 2) / (keep.sum() - 1)),
                               "slope_printed_khz_per_h": slope_obs, "slope_model_khz_per_h": slope_mod,
                               "max_abs_resid_khz": float(np.max(np.abs(resid_khz[keep])))}
    return out


def fit_rotation_speed(theta_grid=np.arange(0.0, 400.1, 1.0)) -> dict:
    """Measure the rotation speed implied by the printout, with the standard solar motion fixed."""
    d = load()
    lo = d["lo_mhz"]
    med = np.convolve(lo, np.ones(3) / 3, mode="same")
    keep = np.abs(lo - med) < 0.003
    keep[[0, -1]] = True
    ssm = _standard_solar_motion()
    rms = []
    zp = []
    for th in theta_grid:
        shape = d["f0_mhz"] * observer_projection(d, ssm + np.array([0, th, 0])) / C_KMS
        z = np.mean(lo[keep] - shape[keep])
        zp.append(z)
        rms.append(np.sqrt(np.mean(((lo - z - shape)[keep] * 1e3) ** 2)))
    rms = np.array(rms)
    i = int(np.argmin(rms))
    ok = rms <= rms[i] * 1.2  # rough range where the fit stays within 20% of best rms
    return {"best_theta_kms": float(theta_grid[i]), "best_rms_khz": float(rms[i]),
            "best_f2LOc_mhz": float(zp[i]), "theta_range_rms_within_20pct": [float(theta_grid[ok].min()), float(theta_grid[ok].max())]}


if __name__ == "__main__":
    import json
    print(json.dumps(fit_all(), indent=1))
    print(json.dumps(fit_rotation_speed(), indent=1))


# --------------------------------------------------------------------------------------------
# Wow! velocity from the printed 2nd LO, for a stated zero point (Méndez et al. 2025, Eq. in Sec. 7)
# --------------------------------------------------------------------------------------------
PEAK_ROW = 60          # EST 22:16:10, channel-2 'U' peak, printed 2nd LO 120.185 MHz (frozen vector)
WOW_CHANNEL = 2
CHANNEL_MHZ = 0.010


def wow_velocity(f2loc_mhz: float, coord_icrs: SkyCoord | None = None, inverted: bool = True) -> dict:
    """Sky frequency and heliocentric radial velocity (radio convention) of the Wow! channel.

    f_c = (f_2LO - f_2LOc) + f0 ;  f_n = f_c + (25.5 - n) * 10 kHz   (Méndez et al. 2025, inverted
    channel order); f_n = f_c + (n - 25.5) * 10 kHz for the original (non-inverted) order.
    v_topo = c (f0 - f_n) / f0 ;  v_helio = v_topo + barycentric correction (Big Ear, event time).
    """
    d = load()
    f0 = d["f0_mhz"]
    f2lo = float(d["lo_mhz"][PEAK_ROW])
    f_c = (f2lo - f2loc_mhz) + f0
    f_n = f_c + ((25.5 - WOW_CHANNEL) if inverted else (WOW_CHANNEL - 25.5)) * CHANNEL_MHZ
    v_topo = C_KMS * (f0 - f_n) / f0
    t = Time(d["mjd_utc"][PEAK_ROW], format="mjd", scale="utc")
    if coord_icrs is None:
        coord_icrs = SkyCoord("19h25m02s", "-26d57m00s")  # Méndez 2025 Table 4, positive horn
    vcorr = coord_icrs.radial_velocity_correction(kind="barycentric", obstime=t,
                                                  location=d["location"]).to(u.km / u.s).value
    return {"f2LO_printed_mhz": f2lo, "f2LOc_mhz": f2loc_mhz, "f_sky_mhz": f_n,
            "v_topo_kms": v_topo, "barycentric_correction_kms": float(vcorr),
            "v_helio_kms": v_topo + float(vcorr), "event_utc": t.isot, "inverted_channels": inverted}


# --------------------------------------------------------------------------------------------
# Published frequency versions, all derived from the same printed 2nd LO value.
# They differ only in the zero point f_2LOc and in the channel order (Méndez et al. 2025, Sec. VII):
#   Kraus 1994: 1420.3556 MHz  = software zero point 120.0 MHz, original channel order
#   Ehman 1997: 1420.4556 MHz  = Kraus + 0.1 MHz first-LO correction (zero point 119.9 MHz), original order
#   Méndez 2025: 1420.726 MHz  = zero point 120.1 MHz, inverted channel order
# The printout fixes f_2LO and the tracking; it cannot fix the zero point or the channel order.
# --------------------------------------------------------------------------------------------
FREQUENCY_VERSIONS = {
    "mendez2025": {"f2loc": 120.1, "inverted": True, "published_mhz": 1420.726},
    "software_zero_point": {"f2loc": 120.0, "inverted": True, "published_mhz": None},
    "ehman1997": {"f2loc": 119.9, "inverted": False, "published_mhz": 1420.4556},
    "kraus1994": {"f2loc": 120.0, "inverted": False, "published_mhz": 1420.3556},
}


def frequency_versions(coord_icrs: SkyCoord | None = None) -> dict:
    out = {}
    for k, v in FREQUENCY_VERSIONS.items():
        r = wow_velocity(v["f2loc"], coord_icrs, inverted=v["inverted"])
        r["published_mhz"] = v["published_mhz"]
        out[k] = r
    return out


# --------------------------------------------------------------------------------------------
# Diagnostics of the tracking fit requested in review: the excluded row, robustness, a likelihood
# interval for the rotation speed, and historical computing conventions.
# --------------------------------------------------------------------------------------------
SIGMA_QUANT_KHZ = 1 / np.sqrt(12)   # rounding of the printed values to 1 kHz


def _keep_mask(lo):
    med = np.convolve(lo, np.ones(3) / 3, mode="same")
    keep = np.abs(lo - med) < 0.003
    keep[[0, -1]] = True
    return keep


def _earth_term(d, geocentric: bool = False):
    t = Time(d["mjd_utc"], format="mjd", scale="utc")
    point = SkyCoord(ra=d["ra1950_h"] * 15 * u.deg, dec=d["dec1950_d"] * u.deg,
                     frame=FK4(equinox="B1950", obstime=t)).icrs
    loc = EarthLocation.from_geocentric(0 * u.m, 0 * u.m, 0 * u.m) if geocentric else d["location"]
    return point, point.radial_velocity_correction(kind="barycentric", obstime=t, location=loc).to(u.km / u.s).value


def _fit(lo, shape_mhz, keep):
    z = float(np.mean(lo[keep] - shape_mhz[keep]))
    r = (lo - z - shape_mhz) * 1e3
    return z, r


def _rotation_profile(d, keep, ngal, earth, base, grid):
    chi2, rms = [], []
    for th in grid:
        shape = d["f0_mhz"] * (earth + ngal @ (base + np.array([0, th, 0]))) / C_KMS
        _, r = _fit(d["lo_mhz"], shape, keep)
        chi2.append(float(np.sum((r[keep] / SIGMA_QUANT_KHZ) ** 2)))
        rms.append(float(np.sqrt(np.mean(r[keep] ** 2))))
    chi2, rms = np.array(chi2), np.array(rms)
    i = int(np.argmin(chi2))
    j = int(np.argmin(np.abs(grid - 250.0)))  # the IAU 1964 value, for comparison
    out = {"best_theta_kms": float(grid[i]), "best_rms_khz": float(rms[i]),
           "chi2_per_dof": float(chi2[i] / (keep.sum() - 2)),
           "rms_at_250_khz": float(rms[j]), "chi2_per_dof_at_250": float(chi2[j] / (keep.sum() - 1))}
    for lab, dchi in (("ci68", 1.0), ("ci95", 3.84)):
        ok = chi2 <= chi2[i] + dchi
        out[lab] = [float(grid[ok].min()), float(grid[ok].max())]
    # rescaled interval: inflate sigma so that chi2/dof = 1 (allows unmodelled systematics)
    s = max(1.0, chi2[i] / (keep.sum() - 2))
    ok = chi2 <= chi2[i] + s * 1.0
    out["ci68_rescaled"] = [float(grid[ok].min()), float(grid[ok].max())]
    return out


def diagnostics(grid=np.arange(150.0, 350.01, 0.25)) -> dict:
    from scipy.optimize import least_squares
    d = load()
    lo = d["lo_mhz"]
    keep = _keep_mask(lo)
    excl = np.flatnonzero(~keep)
    t = Time(d["mjd_utc"], format="mjd", scale="utc")
    out = {"excluded": [{"row": int(i + 1), "utc": t[i].isot, "printed_mhz": float(lo[i]),
                         "previous_mhz": float(lo[i - 1]), "next_mhz": float(lo[i + 1])} for i in excl]}
    point, earth = _earth_term(d)
    ngal = np.array(point.galactic.cartesian.xyz).T
    ssm = _standard_solar_motion()
    hrs = (d["mjd_utc"] - d["mjd_utc"][0]) * 24
    # every convention with and without the excluded row, plus a robust (soft-L1) fit
    allrows = np.ones(lo.size, bool)
    out["frames_all_rows"] = {}
    out["frames_robust"] = {}
    for name, (v, _) in candidate_frames().items():
        shape = d["f0_mhz"] * (earth + ngal @ v) / C_KMS
        _, r = _fit(lo, shape, allrows)
        out["frames_all_rows"][name] = {"rms_khz": float(np.sqrt(np.mean(r ** 2))),
                                        "slope_model_khz_per_h": float(np.polyfit(hrs, shape * 1e3, 1)[0])}
        res = least_squares(lambda z: (lo - z[0] - shape) * 1e3, x0=[np.mean(lo - shape)], loss="soft_l1",
                            f_scale=SIGMA_QUANT_KHZ)
        rr = (lo - res.x[0] - shape) * 1e3
        out["frames_robust"][name] = {"f2LOc_mhz": float(res.x[0]), "median_abs_resid_khz": float(np.median(np.abs(rr))),
                                      "rms_inliers_khz": float(np.sqrt(np.mean(rr[keep] ** 2)))}
    out["slope_printed_all_rows_khz_per_h"] = float(np.polyfit(hrs, lo * 1e3, 1)[0])
    shape64 = d["f0_mhz"] * (earth + ngal @ (ssm + np.array([0, 250.0, 0]))) / C_KMS
    _, r64 = _fit(lo, shape64, keep)
    out["gsr1964_chi2_per_dof"] = float(np.sum((r64[keep] / SIGMA_QUANT_KHZ) ** 2) / (keep.sum() - 1))
    out["gsr1964_max_abs_resid_khz"] = float(np.max(np.abs(r64[keep])))
    out["gsr1964_resid_slope_khz_per_h"] = float(np.polyfit(hrs[keep], r64[keep], 1)[0])
    # rotation speed: likelihood (quantisation-only noise), and under historical conventions
    variants = {}
    variants["baseline"] = _rotation_profile(d, keep, ngal, earth, ssm, grid)
    variants["with_excluded_row"] = _rotation_profile(d, allrows, ngal, earth, ssm, grid)
    _, earth_geo = _earth_term(d, geocentric=True)
    variants["no_diurnal_term"] = _rotation_profile(d, keep, ngal, earth_geo, ssm, grid)
    # pointing taken as coordinates of date but treated as B1950 (no precession applied)
    pt_date = SkyCoord(ra=d["ra1950_h"] * 15 * u.deg, dec=d["dec1950_d"] * u.deg,
                       frame=FK4(equinox=Time(d["mjd_utc"][0], format="mjd"), obstime=t))
    ng_date = np.array(pt_date.galactic.cartesian.xyz).T
    variants["pointing_equinox_of_date"] = _rotation_profile(d, keep, ng_date, earth, ssm, grid)
    # standard solar motion apex taken in B1950 instead of B1900 coordinates
    apex50 = SkyCoord(ra=270 * u.deg, dec=30 * u.deg, frame=FK4(equinox="B1950")).galactic
    ssm50 = _galactic_vector(20.0, apex50.l.deg, apex50.b.deg)
    variants["ssm_apex_B1950"] = _rotation_profile(d, keep, ngal, earth, ssm50, grid)
    # a pure rotation vector without any solar-motion term
    variants["no_solar_motion"] = _rotation_profile(d, keep, ngal, earth, np.zeros(3), grid)
    out["rotation_speed"] = variants
    return out

