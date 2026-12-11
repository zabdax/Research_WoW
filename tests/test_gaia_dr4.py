"""Checks for the joint Schelling-test pipeline against hand-computable answers."""
import numpy as np
import pytest
from astropy.coordinates import SkyCoord
import astropy.units as u
from astropy.table import Table

from research.gaia_dr4 import config as C
from research.gaia_dr4 import fields as F
from research.gaia_dr4 import physics as P
from research.gaia_dr4 import joint as J


def test_frame_test_reproduces_mendez_lsr_velocity():
    c = F.horn_centres("mendez2025")["pos"]
    pred = P.frame_predictions(c)
    v_lsr_obs = C.V_HELIO_OBS - pred["lsr_schoenrich2010"]  # observed velocity referred to LSR
    assert v_lsr_obs == pytest.approx(-74.0, abs=1.0)        # Mendez 2025 Table 4: -74 +/- 2


def test_all_universal_frames_excluded_for_frozen_velocity():
    c = F.horn_centres("mendez2025")["pos"]
    rows = P.frame_table(c)
    assert all(r["tolerance_multiples"] > 10 for r in rows)


def test_ellipsoid_delay_limits():
    # star directly behind Earth relative to the event (theta=180 deg): delay = 2d
    d, D = np.array([[0.1]]), np.array([[2.0]])
    assert P.ellipsoid_delay_years(d, D, np.array([[-1.0]]))[0, 0] == pytest.approx(2 * 0.1 * P.LY_PER_KPC)
    # star between event and Earth on the line of sight (theta=0, d<D): delay = 0
    assert P.ellipsoid_delay_years(d, D, np.array([[1.0]]))[0, 0] == pytest.approx(0.0, abs=1e-9)


def test_ellipsoid_shell_matches_feasibility_numbers():
    # Tycho shell at ~94 pc for the Wow! direction (feasibility check, 2026-12-11)
    star = SkyCoord(["19h25m02s"], ["-26d57m"])
    ev = [e for e in C.EVENTS if e["name"] == "Tycho_SN1572"][0]
    d = np.full((1, 2000), 0.0941)
    p, tc = P.ellipsoid_match_prob(star, d, ev, window_yr=5.0, rng=np.random.default_rng(0))
    assert abs(tc[0] - C.EVENT_YEAR) < 6
    d_far = np.full((1, 2000), 0.130)
    p_far, _ = P.ellipsoid_match_prob(star, d_far, ev, window_yr=5.0, rng=np.random.default_rng(0))
    assert p_far[0] == 0.0


def test_distance_sampler_high_snr():
    d = P.sample_distances([10.0], [0.01], n=5000, rng=np.random.default_rng(1))
    assert np.median(d) == pytest.approx(0.1, rel=1e-3)


def test_rv_match_prob():
    p = P.rv_match_prob([-84.0, 0.0, np.nan], [0.5, 0.5, 1.0], tol=1.5)
    assert p[0] > 0.99 and p[1] < 1e-6 and np.isnan(p[2])


def test_eirp_at_1kpc():
    # 4 pi (3.0857e19 m)^2 * 256e-26 W/m^2/Hz * 1e4 Hz = 3.06e20 W
    assert P.min_eirp_w(1.0, 256.0) == pytest.approx(3.063e20, rel=2e-3)


def test_membership_weight_shapes():
    c = F.horn_centres("mendez2025")["pos"]
    w = F.membership_weight([c.ra.deg, c.ra.deg, c.ra.deg + 1], [c.dec.deg, c.dec.deg + 0.5, c.dec.deg], c, "beam", 0)
    assert w[0] == pytest.approx(1.0) and w[1] == 0.0 and w[2] < 1e-6


def test_box_adql_uses_spatial_index():
    q = F.box_adql(F.query_centres()["pos"])
    assert "CONTAINS(POINT('ICRS', ra, dec), CIRCLE(" in q and "gaiadr4.gaia_source" in q


def test_control_fields_deterministic_and_away_from_wow():
    a = F.control_fields(20)
    b = F.control_fields(20)
    assert [x["id"] for x in a] == [x["id"] for x in b]
    assert np.allclose([x["pos"].ra.deg for x in a], [x["pos"].ra.deg for x in b])
    wow = F.wow_centre()
    assert all(x["pos"].separation(wow).deg > 2.5 for x in a)
    assert all(C.CONTROL["b_range"][0] <= x["b"] <= C.CONTROL["b_range"][1] for x in a)


def test_analyse_end_to_end_synthetic():
    """A planted star at RV -84 on the Tycho shell inside the beam must dominate the joint score."""
    from scipy.optimize import brentq
    c = F.horn_centres("mendez2025")
    ev = [e for e in C.EVENTS if e["name"] == "Tycho_SN1572"][0]
    cos_t = np.cos(c["pos"].separation(SkyCoord(ev["ra"], ev["dec"])).rad)
    # distance whose crossing epoch is 5 yr before arrival (middle of the 10-yr window), D = 3.25 kpc
    target = C.EVENT_YEAR - 5 - ev["t_earth"]
    d_shell = brentq(lambda d: P.ellipsoid_delay_years(d, 3.25, cos_t) - target, 0.01, 1.0)
    rows = {"source_id": [1, 2, 3], "ra": [c["pos"].ra.deg] * 3, "dec": [c["pos"].dec.deg] * 3,
            "parallax": [1 / d_shell, 2.0, 0.5], "parallax_error": [0.002, 0.05, 0.05],
            "radial_velocity": [-84.0, -10.0, np.nan], "radial_velocity_error": [0.3, 1.0, np.nan]}
    tpos = Table(rows)
    tneg = Table({k: v[:0] for k, v in rows.items()})
    schemes = {"x": {"pos": (c["pos"], "beam", 0.0), "neg": (c["neg"], "beam", 0.0)}}
    t, summ = J.analyse({"pos": tpos, "neg": tneg}, schemes, n_mc=1000)
    s = summ["x"]
    assert s["E_joint_barycentre_corrected_w10"] > 0.3
    best = int(np.argmax(np.nan_to_num(t["p_rv_barycentre_corrected"]) * np.nan_to_num(t["p_ell_any_w10"])))
    assert t["source_id"][best] == 1


def test_closed_form_distance_inverts_delay():
    d = np.array([0.05, 0.3, 1.2]); D = 2.5; c = np.cos(np.radians([20.0, 95.0, 170.0]))
    tau = P.ellipsoid_delay_years(d, D, c)
    assert np.allclose(P.ellipsoid_distance_for_delay(tau, D, c), d, rtol=1e-10)


def test_exact_matches_monte_carlo():
    """The closed-form method and the brute-force Monte Carlo must agree (independent check)."""
    c = F.horn_centres("mendez2025")["neg"]
    star = SkyCoord([c.ra.deg] * 4 * u.deg, [c.dec.deg] * 4 * u.deg)
    plx = np.array([1 / 0.0926, 1 / 0.0926, 1 / 0.56, 0.8])     # near Tycho shell / SN1006 shell / poor
    err = np.array([0.004, 0.06, 0.02, 0.6])
    for ev in C.EVENTS:
        for w in (1.0, 10.0):
            post = P.DistancePosterior(plx, err)
            pe, _ = P.ellipsoid_match_prob_exact(star, post, ev, w, n_ev=4096, rng=np.random.default_rng(3))
            d = P.sample_distances(plx, err, n=40000, rng=np.random.default_rng(4))
            pm, _ = P.ellipsoid_match_prob(star, d, ev, w, rng=np.random.default_rng(5))
            assert np.allclose(pe, pm, atol=0.01), (ev["name"], w, pe, pm)


def test_event_constants_verified_and_sane():
    for e in C.EVENTS:
        assert e["status"] == "verified", e["name"]
        assert "Green & Stephenson" in e["ref"] or e["name"] == "CasA"
        assert 1000 < e["t_earth"] < C.EVENT_YEAR
    alt = {e["name"]: e for e in C.events_variant("alt")}
    assert alt["SN1006"]["dist"][0] == 1.70 and alt["CasA"]["t_earth"] == 1680.6
    assert alt["Kepler_SN1604"] == [e for e in C.EVENTS if e["name"] == "Kepler_SN1604"][0]


def test_printout_lo_requires_galactic_tracking():
    """The printed 2nd-LO drift is reproduced only by Galactic-standard-of-rest tracking."""
    from research.gaia_dr4 import lo_frame as LF
    fit = LF.fit_all()["frames"]
    assert fit["GSR_IAU1964_250"]["rms_resid_khz"] < 0.6            # at the 1 kHz print quantisation
    for lsr in ("barycentric_only", "LSR_standard_20kms", "LSR_Schoenrich2010"):
        assert fit[lsr]["rms_resid_khz"] > 5.0
    assert abs(fit["GSR_IAU1964_250"]["fitted_f2LOc_mhz"] - 120.0) < 0.02   # software zero point


def test_wow_velocity_reproduces_mendez_table4():
    from research.gaia_dr4 import lo_frame as LF
    r = LF.wow_velocity(120.1)
    assert r["f_sky_mhz"] == pytest.approx(1420.726, abs=0.001)   # Méndez 2025 Sec. 7
    assert r["v_helio_kms"] == pytest.approx(-84.0, abs=1.0)       # Méndez 2025 Table 4
    alt = LF.wow_velocity(120.0)["v_helio_kms"]
    assert alt == pytest.approx(C.VELOCITY_SCENARIOS["software_zero_point"], abs=0.05)


def test_hephaistos_preselection_criteria():
    from research.gaia_dr4 import anomalies as A
    base = {"parallax": 5.0, "w3mpro_error": 0.1, "w4mpro_error": 0.2, "ext_flag": 0, "ruwe": 1.0,
            "classprob_dsc_combmod_star": 0.99}
    rows = [dict(base),
            dict(base, parallax=3.0),              # beyond 300 pc
            dict(base, w4mpro_error=0.4),          # W4 SNR = 2.7 < 3.5
            dict(base, ext_flag=1),                # extended
            dict(base, ruwe=1.5),                  # astrometric binary
            dict(base, classprob_dsc_combmod_star=0.5)]
    tab = Table(rows=[[r[k] for k in base] for r in rows], names=list(base))
    assert A.hephaistos_preselect(tab).tolist() == [True, False, False, False, False, False]


def test_anomaly_tables_deduplicated(tmp_path):
    from research.gaia_dr4.run import load_anomaly_tables, NSS_TABLES
    hdr = "source_id,solution_type,ra,dec\n"
    paths = {}
    for k in (*NSS_TABLES, "ir"):
        for h in ("pos", "neg"):
            p = tmp_path / f"{k}_{h}.csv"
            p.write_text(hdr + "42,Orbital,291.3,-26.95\n")
            paths[f"{k}_{h}"] = p
    nss, ir = load_anomaly_tables(paths)
    assert all(len(v) == 1 for v in nss.values()) and len(ir) == 1


def test_earth_targeted_frame_matches_velocity_convention():
    # A beacon arriving at the rest frequency at Big Ear has v_topo = 0, so its heliocentric
    # velocity is the barycentric correction used to turn the printout into v_helio.
    from research.gaia_dr4 import lo_frame as LO
    c = F.horn_centres("mendez2025")["pos"]
    pred = P.frame_predictions(c)["earth_targeted_topocentric"]
    w = LO.wow_velocity(120.1)
    assert pred == pytest.approx(w["v_helio_kms"] - w["v_topo_kms"], abs=0.05)
    assert pred < 0  # in mid-August Earth's orbital motion carries it away from this direction


def test_injected_senders_sit_on_their_ellipsoid_at_the_signal_velocity():
    from research.gaia_dr4 import injection as I
    rng = np.random.default_rng(1)
    n = 40
    stars = Table({"ra": np.full(n, 291.26), "dec": np.full(n, -26.95), "m_beam": np.linspace(0.1, 1, n),
                   "d_med_kpc": np.geomspace(0.05, 5, n), "parallax_error": np.full(n, 0.02),
                   "radial_velocity": np.zeros(n), "radial_velocity_error": np.full(n, 1.0)})
    inj = I.plant(stars, 3, rng)
    assert len(inj) == 3 * len(C.EVENTS) * len(C.REACTION_WINDOWS_YR)
    arrive = (np.asarray(inj["t_e_true"]) + np.asarray(inj["lag_yr"])
              + P.ellipsoid_delay_years(np.asarray(inj["d_true_kpc"]), np.asarray(inj["D_true_kpc"]),
                                        np.asarray(inj["cos_theta"])))
    assert np.allclose(arrive, C.EVENT_YEAR, atol=1e-6)
    assert np.all(np.asarray(inj["lag_yr"]) <= np.asarray(inj["window"]))
    v = np.asarray(inj["radial_velocity"])
    assert abs(np.mean(v) - C.VELOCITY_SCENARIOS[C.PRIMARY_VELOCITY]) < 1.0
