"""Frozen inputs for the joint hydrogen-line Schelling test of the Wow! signal.

Every number here carries a source label. Supernova dates and distances were checked
against primary papers on 2026-12-11 (status "verified"); see the "ref" fields.
"""
from __future__ import annotations

# --------------------------------------------------------------------------
# Signal (Mendez et al. 2025, arXiv:2508.10657v1, Table 4; frozen vector
# research/data/mendez_evidence_vector.yaml)
# --------------------------------------------------------------------------
EVENT_UTC = "1977-08-16T03:16:06"     # 22:16:06 EST, frozen v1 fit time
EVENT_YEAR = 1977.6219                # decimal year of the arrival, same convention as EVENTS (days/365.25)
C_KMS = 299792.458
HI_REST_MHZ = 1420.4056               # OFREQ in the Ohio-SETI record; Méndez et al. 2025 Sec. 7
CHANNEL_HZ = 1.0e4                    # Ohio SETI channel spacing (Méndez et al. 2025 Sec. 7)
CHANNEL_KMS = C_KMS * CHANNEL_HZ / (HI_REST_MHZ * 1e6)   # = 2.11 km/s, derived
FLUX_SCENARIOS_JY = {"mendez2025_lower_bound": 256.0, "phl2026_outreach": 300.0}
BANDWIDTH_HZ = CHANNEL_HZ             # instrumental channel, not a physical width

# Heliocentric velocity of the Wow! channel. Both scenarios are computed from the printed 2nd LO by
# research/gaia_dr4/lo_frame.wow_velocity (reproduction of Méndez et al. 2025 Sec. 7):
#  - "mendez2025": zero point 120.1 MHz (Méndez's hardware-corrected value before 1977 Dec 13);
#    reproduces their Table 4 value of -84 +/- 1 km/s (we get -84.42).
#  - "software_zero_point": 120.0 MHz, the software setting Méndez report for the same period and the
#    value our fit to the printed LO drift recovers (lo_frame.fit_all); applies if the 0.1 MHz
#    hardware step does not. Sensitivity case only.
#  - "ehman1997", "kraus1994": the two earlier published frequencies (1420.4556 and 1420.3556 MHz),
#    which use the original (non-inverted) channel order; lo_frame.frequency_versions derives both
#    from the same printed 2nd LO (zero points 119.9 and 120.0 MHz). Sensitivity cases requested in
#    review, because the channel-order inversion of Méndez et al. is not independently verifiable.
# tests/test_gaia_dr4.py checks every value against lo_frame to 0.01 km/s.
VELOCITY_SCENARIOS = {"mendez2025": -84.0, "software_zero_point": -105.52,
                      "ehman1997": -27.43, "kraus1994": -6.32}
PRIMARY_VELOCITY = "mendez2025"
V_HELIO_OBS = VELOCITY_SCENARIOS[PRIMARY_VELOCITY]
V_HELIO_ERR = 1.0                     # km/s, Méndez et al. 2025 Table 4

# Sender-frame acceptance intervals on the host star's heliocentric RV (km/s): the physical
# half-width within which the star's TRUE velocity must lie relative to the TRUE signal
# velocity for the signal to fall in the observed channel (physics.rv_match_prob derives the
# match probability from this interval plus BOTH measurement uncertainties; see the audit
# report for the derivation). Scenario choices:
#  barycentre_corrected: the signal was detected in one 10 kHz channel, so the true sender
#    velocity must lie within half a channel of the true signal velocity.
#  planet_orbit_uncorrected: sender on an Earth-like orbit that does not remove its orbital
#    motion; Earth's mean orbital speed (29.78 km/s, IAU) bounds the uncorrected term.
RV_TOLERANCES = {
    "barycentre_corrected": CHANNEL_KMS / 2,  # 1.055 km/s (half channel)
    "planet_orbit_uncorrected": 29.78,
}
# Frame-test tolerance unit (km/s): quadrature sum of the signal-velocity error and half a
# channel. Used ONLY to express frame-test offsets in tolerance multiples (physics.frame_table
# and the manuscript's frame section); it is not a likelihood width.
FRAME_TOLERANCE_KMS = (V_HELIO_ERR**2 + (CHANNEL_KMS / 2) ** 2) ** 0.5  # 1.45

# Big Ear site: OBS_COORD in the Ohio-SETI record (lon, lat). Height is not recorded; the Earth
# rotation term depends on it at the < 1 m/s level, so sea level is used.
BIG_EAR = {"lat_deg": 40.2567, "lon_deg": -83.0336, "height_m": 0.0}

# Radial-velocity quality (Gaia DR3 criterion of Katz et al. 2023, A&A 674, A5, Sec. 6): a star
# whose epoch RVs are inconsistent with a constant (rv_chisq_pvalue <= 0.01, rv_renormalised_gof > 4,
# rv_nb_transits >= 10) is a probable unresolved binary; its mean RV need not be the systemic one.
RV_VARIABLE = {"chisq_pvalue_max": 0.01, "gof_min": 4.0, "min_transits": 10}

# Systemic velocities: for sources with has_systemic_rv, the velocity used in the test is
# all_source_rvs.radial_velocity_sys (and its error), NOT gaia_source.radial_velocity.
# Verified source-by-source in the Wow! field (2026-12-12): gaia_source.radial_velocity is
# copied from the systemic solution only when radial_velocity_origin is rvs_two_body_orbit;
# for nss_two_body_orbit origins (and one all_source_rvs origin) it differs from
# radial_velocity_sys by up to 6.7 km/s. See joint.effective_rv.
#
# Radial-velocity error floor (ANALYSIS CHOICE, stated in the paper): catalogue formal stellar
# errors below RV_ERROR_FLOOR_KMS are treated as that floor before being combined with the
# signal-velocity uncertainty (physics.rv_match_prob), i.e. a minimum systematic level below
# which the formal stellar error is not trusted. The no-floor statistic
# (E_joint...__nofloor, catalogue stellar errors as published) is computed alongside and
# calibrated on the same controls. Injection generation uses the same floored total stellar
# uncertainty, so simulation and detector share one measurement model.
RV_ERROR_FLOOR_KMS = 0.5

# Common-mode parallax systematics (ANALYSIS CHOICE): the DR4 bias model addresses the main
# large-angular-scale dependencies; residual small-scale (down to ~0.1 deg) variation remains
# (Lindegren et al. 2026). The beam-weighted footprint per horn is ~8 arcmin (RA) x 40 arcmin
# (Dec, primary model) and the horns sit ~38 arcmin apart, so a residual at the 0.1 deg scale
# need not be constant across a horn pair. We therefore compute, as labelled sensitivities:
#  - common-mode shifts: every parallax in a field shifted by +/-0.02 mas (20 uas, above the
#    ~10 uas scale of documented small-scale residuals), same shift over both horns;
#  - horn-differential shifts: +0.02 mas on the positive horn, -0.02 on the negative (and the
#    reverse), i.e. a step at the horn separation;
#  - RA/Dec gradients: linear ramps reaching +/-0.02 mas at the field edges (normalised by
#    each field's own RA/Dec span in joint.star_probabilities).
# Together these bracket uniform, stepped and linearly-varying residual patterns at the
# documented amplitude scale; they are conservative sensitivities, not a validated covariance
# model (no public DR4 small-scale parallax covariance is available to us).
PARALLAX_COMMON_SHIFT_MAS = 0.02
PARALLAX_GRADIENT_EDGE_MAS = 0.02

# Parallax uncertainty inflation (sensitivity grid, not a correction): Hernandez et al. 2026
# (Gaia DR4 astrometric solution, Sect. 7.4) state that DR4 formal astrometric uncertainties
# are generally underestimated by a moderate factor, usually 1.05 to 1.3, seen in quasar
# parallaxes and bright-star binary/cluster differences, and that no general prescription
# exists. We therefore bracket that documented range with multiplicative factors applied to
# every parallax error, in both the Wow! field and every control field.
PARALLAX_INFLATION_FACTORS = (1.05, 1.15, 1.30)

# ANALYSIS PARAMETERS (choices, not measurements). Each is reported as a stated scenario:
# reaction windows, query box sizes, control-field ranges and EDSD length scale below.

# --------------------------------------------------------------------------
# Localisation versions (J2000). RA errors are the stated statistical errors.
# --------------------------------------------------------------------------
DEC_CENTRE = "-26d57m00s"
DEC_HALF_WIDTH_ARCMIN = 20.0           # +/- 20' (declination fan-beam extent)
BEAM_FWHM_RA_ARCMIN = 8.0              # Big Ear RA beamwidth assumed by Mendez 2025
BEAM_FWHM_DEC_ARCMIN = 40.0            # Big Ear Dec beamwidth near 1420 MHz (OSU Radio Observatory
                                       # history, bigear.org); used only for the Gaussian-Dec beam variant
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
# Dates (verified 2026-12-11): first sighting as recorded on Earth, from Green & Stephenson 2003
# (arXiv:astro-ph/0301603). Decimal year = (day of year - 0.5)/365.25. Pre-1582 dates are Julian
# calendar; the <=10 d Julian/Gregorian offset is absorbed into t_err (>= 0.03 yr), negligible
# against the 1-yr and 10-yr reaction windows. Cas A was not recorded; its date is the
# expansion-convergence epoch (an Earth-frame epoch, since all proper motions are measured here).
# "alt": literature alternatives run as sensitivity cases (research/gaia_dr4 sensitivity command).
EVENTS = [
    {"name": "SN1006", "ra": "15h02m48s", "dec": "-41d57m00s", "t_earth": 1006.327, "t_err": 0.03,
     "dist": (2.17, 0.08, 0.08),
     "ref": "date: AD 1006 Apr 30 (Arab records; China/Japan May 1), Green & Stephenson 2003; "
            "distance: Winkler, Gupta & Long 2003, ApJ 585, 324 (Halpha proper motion)",
     "alt": {"dist": (1.70, 0.10, 0.10), "why": "shorter distances from revised Halpha shock-speed models"},
     "status": "verified"},
    {"name": "Crab_SN1054", "ra": "05h34m31.9s", "dec": "+22d00m52s", "t_earth": 1054.505, "t_err": 0.03,
     "dist": (1.90, 0.18, 0.22),
     "ref": "date: AD 1054 Jul 4, Green & Stephenson 2003; distance: VLBI parallax of the Crab pulsar, "
            "Lin et al. 2023, ApJ (arXiv:2306.01617), consistent with Gaia EDR3 2.08 (+0.78/-0.45) kpc",
     "status": "verified"},
    {"name": "SN1181_Pa30", "ra": "00h53m11.2s", "dec": "+67d30m02s", "t_earth": 1181.595, "t_err": 0.03,
     "dist": (2.30, 0.11, 0.12),
     "ref": "date: AD 1181 Aug 6, Green & Stephenson 2003; distance: Gaia EDR3 (Bailer-Jones et al. 2021) "
            "for Parker's star, 2297 +122/-114 pc, as used by Ritter et al. 2021",
     "status": "verified"},
    {"name": "Tycho_SN1572", "ra": "00h25m21s", "dec": "+64d08m00s", "t_earth": 1572.850, "t_err": 0.03,
     "dist": ("uniform", 2.5, 4.0),
     "ref": "date: AD 1572 Nov 6 (Korea; Maurolycus in Europe), Green & Stephenson 2003; distance: "
            "spread of modern estimates, Kozlova & Blinnikov 2018 (2.8+/-0.4), light echoes 3.2, "
            "Hayato et al. 2010 (4+/-1); uniform 2.5-4.0 kpc covers them",
     "status": "verified"},
    {"name": "Kepler_SN1604", "ra": "17h30m41s", "dec": "-21d29m00s", "t_earth": 1604.773, "t_err": 0.01,
     "dist": (5.1, 0.7, 0.8),
     "ref": "date: AD 1604 Oct 9 (Europe and China), Green & Stephenson 2003; distance: Sankrit et al. "
            "2016, ApJ 817, 36 (HST Balmer proper motions); Ruiz-Lapuente 2017 gives 5.0+/-0.6",
     "status": "verified"},
    {"name": "CasA", "ra": "23h23m24s", "dec": "+58d48m54s", "t_earth": 1671.3, "t_err": 0.9,
     "dist": (3.4, 0.1, 0.3),
     "ref": "date: outer-knot convergence AD 1671.3+/-0.9, Thorstensen, Fesen & van den Bergh 2001, "
            "AJ 122, 297; distance: 3.4 +0.3/-0.1 kpc, Reed et al. 1995",
     "alt": {"t_earth": 1680.6, "t_err": 0.5,
             "why": "AD 1680 if ejecta decelerated (Thorstensen et al. 2001), Flamsteed's possible sighting"},
     "status": "verified"},
]
def events_variant(variant: str = "primary") -> list[dict]:
    """EVENTS, or EVENTS with each literature alternative ("alt") substituted."""
    if variant == "primary":
        return EVENTS
    if variant != "alt":
        raise ValueError(variant)
    out = []
    for e in EVENTS:
        e2 = dict(e)
        e2.update({k: v for k, v in e.get("alt", {}).items() if k != "why"})
        out.append(e2)
    return out


# A sender transmits after seeing the event. The signal reaches Earth at
# t_cross + delay, 0 <= delay <= REACTION_WINDOW_YR.
REACTION_WINDOWS_YR = (1.0, 10.0)      # analysis choice: sender reaction time after seeing the event, reported per window
PRIMARY_REACTION_WINDOW_YR = 1.0

# --------------------------------------------------------------------------
# Distances from parallax: EDSD prior (Bailer-Jones 2015) with length scale L.
# --------------------------------------------------------------------------
EDSD_L_KPC = 1.35                       # Bailer-Jones 2015 / Astraatmadja & Bailer-Jones 2016 EDSD prior scale (analysis choice)
PARALLAX_ZERO_POINT_MAS = 0.0          # global offset, kept at zero: DR4 provides a per-source model
# Per-source parallax treatments. DR4 defines bias = measured - true parallax and publishes a
# tentative per-source model (tentative_parallax_bias; Lindegren et al. 2026, A&A,
# doi:10.1051/0004-6361/202661211), so the corrected parallax is parallax - tentative_parallax_bias.
#  none:            catalogue parallax (the original analysis)
#  dr4_bias:        parallax - tentative_parallax_bias (primary)
#  dr4_bias_syst:   as dr4_bias, with |tentative_parallax_bias| added in quadrature to the error,
#                   i.e. the correction treated as uncertain at the level of its own size
PARALLAX_TREATMENTS = ("none", "dr4_bias", "dr4_bias_syst")
PRIMARY_PARALLAX = "dr4_bias"
N_MC = 4000
RNG_SEED = 19770815

# --------------------------------------------------------------------------
# Control fields: same Galactic latitude band, nearby longitudes, away from Wow!.
# --------------------------------------------------------------------------
CONTROL = {"n_fields": 1000, "b_range": (-21.0, -16.5), "l_range": (-20.0, 45.0),
           "min_sep_from_wow_deg": 3.0, "seed": 20261211}
