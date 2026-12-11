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
