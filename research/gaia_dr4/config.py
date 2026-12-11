"""Frozen inputs for the joint hydrogen-line Schelling test of the Wow! signal.

Every number here carries a source label. Values tagged ``verify`` must be checked
against the primary paper before the manuscript is frozen; they are used now only
to build and exercise the pipeline.
"""
from __future__ import annotations

# --------------------------------------------------------------------------
# Signal (Mendez et al. 2025, arXiv:2508.10657v1, Table 4; frozen vector
# research/data/mendez_evidence_vector.yaml)
# --------------------------------------------------------------------------
EVENT_UTC = "1977-08-16T03:16:06"     # 22:16:06 EST, frozen v1 fit time
EVENT_YEAR = 1977.6205                # decimal year of the arrival
V_HELIO_OBS = -84.0                   # km/s, Table 4 (DERIVED, reproduction pending)
V_HELIO_ERR = 1.0                     # km/s
CHANNEL_KMS = 2.11                    # 10 kHz channel at 1420 MHz
FLUX_SCENARIOS_JY = {"mendez2025_lower_bound": 256.0, "phl2026_outreach": 300.0}
BANDWIDTH_HZ = 1.0e4                  # instrumental channel, not a physical width

# Sender-frame tolerances on the host star's heliocentric RV (km/s).
RV_TOLERANCES = {
    "barycentre_corrected": (V_HELIO_ERR**2 + (CHANNEL_KMS / 2) ** 2) ** 0.5,  # ~1.5
    "planet_orbit_uncorrected": 30.0,
}

# Big Ear site (approximate; Delaware, Ohio)
BIG_EAR = {"lat_deg": 40.0703, "lon_deg": -83.0397, "height_m": 280.0}

# --------------------------------------------------------------------------
# Localisation versions (J2000). RA errors are the stated statistical errors.
# --------------------------------------------------------------------------
DEC_CENTRE = "-26d57m00s"
DEC_HALF_WIDTH_ARCMIN = 20.0           # +/- 20' (declination fan-beam extent)
BEAM_FWHM_RA_ARCMIN = 8.0              # Big Ear RA beamwidth assumed by Mendez 2025
LOCALISATIONS = {
    "ehman2017":  {"pos": "19h25m31s", "neg": "19h28m22s", "ra_err_s": 10.0,
                   "source": "Ehman 30th-anniversary report (J2000)"},
    "mendez2025": {"pos": "19h25m02s", "neg": "19h27m55s", "ra_err_s": 3.0,
                   "source": "Mendez et al. 2025 Table 4 (frozen v1)"},
    "phl2026":    {"pos": "19h25m26s", "neg": "19h28m18s", "ra_err_s": 5.0,
                   "source": "PHL Arecibo Wow! data page, Sep 2026 (unadopted, sensitivity only)"},
}
PRIMARY_LOCALISATION = "mendez2025"

# Query superset box per horn: centred on the mean of all versions, wide enough
# for every localisation plus one beam FWHM.
QUERY_HALF_RA_ARCMIN = 12.0            # on-sky arcmin
QUERY_HALF_DEC_ARCMIN = 22.0

# --------------------------------------------------------------------------
# Conspicuous events for the SETI Ellipsoid (Davenport et al. 2022, AJ).
# t_earth: decimal year the event was (or would have been) seen from Earth.
# Distances: (median, lower_sigma, upper_sigma) kpc, or ("uniform", lo, hi).
# --------------------------------------------------------------------------
EVENTS = [
    {"name": "SN1006", "ra": "15h02m48s", "dec": "-41d57m00s", "t_earth": 1006.33, "t_err": 0.05,
     "dist": (2.18, 0.08, 0.08), "ref": "Winkler, Gupta & Long 2003", "status": "verify"},
    {"name": "Crab_SN1054", "ra": "05h34m31.9s", "dec": "+22d00m52s", "t_earth": 1054.51, "t_err": 0.01,
     "dist": (2.0, 0.5, 0.5), "ref": "Trimble 1973; Kaplan et al. 2008", "status": "verify"},
    {"name": "SN1181_Pa30", "ra": "00h53m11.2s", "dec": "+67d30m02s", "t_earth": 1181.60, "t_err": 0.02,
     "dist": (2.3, 0.1, 0.1), "ref": "Ritter et al. 2021", "status": "verify"},
    {"name": "Tycho_SN1572", "ra": "00h25m21s", "dec": "+64d08m00s", "t_earth": 1572.86, "t_err": 0.01,
     "dist": ("uniform", 2.5, 4.0), "ref": "range in the literature (Hayato 2010; Tian & Leahy 2011)", "status": "verify"},
    {"name": "Kepler_SN1604", "ra": "17h30m41s", "dec": "-21d29m00s", "t_earth": 1604.77, "t_err": 0.01,
     "dist": (5.1, 0.7, 0.8), "ref": "Sankrit et al. 2016", "status": "verify"},
    {"name": "CasA", "ra": "23h23m24s", "dec": "+58d48m54s", "t_earth": 1671.3, "t_err": 0.9,
     "dist": (3.4, 0.1, 0.3), "ref": "Thorstensen et al. 2001 (date); Reed et al. 1995 (distance)", "status": "verify"},
]
# A sender transmits after seeing the event. The signal reaches Earth at
# t_cross + delay, 0 <= delay <= REACTION_WINDOW_YR.
REACTION_WINDOWS_YR = (1.0, 10.0)
PRIMARY_REACTION_WINDOW_YR = 1.0

# --------------------------------------------------------------------------
# Distances from parallax: EDSD prior (Bailer-Jones 2015) with length scale L.
# --------------------------------------------------------------------------
EDSD_L_KPC = 1.35
PARALLAX_ZERO_POINT_MAS = 0.0          # sensitivity knob; DR4 zero point not yet adopted
N_MC = 4000
RNG_SEED = 19770815

# --------------------------------------------------------------------------
# Control fields: same Galactic latitude band, nearby longitudes, away from Wow!.
# --------------------------------------------------------------------------
CONTROL = {"n_fields": 1000, "b_range": (-21.0, -16.5), "l_range": (-20.0, 45.0),
           "min_sep_from_wow_deg": 3.0, "seed": 20261211}
