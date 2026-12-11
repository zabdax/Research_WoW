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


def wow_velocity(f2loc_mhz: float, coord_icrs: SkyCoord | None = None) -> dict:
    """Sky frequency and heliocentric radial velocity (radio convention) of the Wow! channel.

    f_c = (f_2LO - f_2LOc) + f0 ;  f_n = f_c + (25.5 - n) * 10 kHz   (Méndez et al. 2025)
    v_topo = c (f0 - f_n) / f0 ;  v_helio = v_topo + barycentric correction (Big Ear, event time).
    """
    d = load()
    f0 = d["f0_mhz"]
    f2lo = float(d["lo_mhz"][PEAK_ROW])
    f_c = (f2lo - f2loc_mhz) + f0
    f_n = f_c + (25.5 - WOW_CHANNEL) * CHANNEL_MHZ
    v_topo = C_KMS * (f0 - f_n) / f0
    t = Time(d["mjd_utc"][PEAK_ROW], format="mjd", scale="utc")
    if coord_icrs is None:
        coord_icrs = SkyCoord("19h25m02s", "-26d57m00s")  # Méndez 2025 Table 4, positive horn
    vcorr = coord_icrs.radial_velocity_correction(kind="barycentric", obstime=t,
                                                  location=d["location"]).to(u.km / u.s).value
    return {"f2LO_printed_mhz": f2lo, "f2LOc_mhz": f2loc_mhz, "f_sky_mhz": f_n,
            "v_topo_kms": v_topo, "barycentric_correction_kms": float(vcorr),
            "v_helio_kms": v_topo + float(vcorr), "event_utc": t.isot}
