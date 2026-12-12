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
    # coherent model: denominator sqrt(s_star^2 + sigma_sig^2), tol = physical half-width
    from scipy.stats import norm as _n
    p = P.rv_match_prob([-84.0, 0.0, np.nan], [0.5, 0.5, 1.0], tol=C.CHANNEL_KMS / 2, v_target=-84.0)
    s = np.hypot(0.5, C.V_HELIO_ERR)
    assert p[0] == pytest.approx(2 * _n.cdf((C.CHANNEL_KMS / 2) / s) - 1) and p[1] < 1e-6 and np.isnan(p[2])


def test_rv_match_prob_matches_independent_monte_carlo():
    """Independent check: sample both true velocities from their posteriors and count matches;
    must agree with the closed form (different code path than the helper under test)."""
    rng = np.random.default_rng(7)
    v_star_obs, v_sig_obs, s_star, s_sig, delta = -80.0, -84.0, 2.0, 1.0, C.CHANNEL_KMS / 2
    vs = rng.normal(v_star_obs, s_star, 400_000)
    vg = rng.normal(v_sig_obs, s_sig, 400_000)
    mc = float(np.mean(np.abs(vs - vg) <= delta))
    p = P.rv_match_prob([v_star_obs], [s_star], tol=delta, v_target=v_sig_obs, floor=0.0)[0]
    assert mc == pytest.approx(p, abs=0.004)
    # limits: both uncertainties -> 0 gives the indicator of the acceptance interval
    p_in = P.rv_match_prob([-84.5], [0.0], tol=delta, v_target=-84.0, floor=0.0, sigma_sig=0.0)[0]
    p_out = P.rv_match_prob([-80.0], [0.0], tol=delta, v_target=-84.0, floor=0.0, sigma_sig=0.0)[0]
    assert p_in == pytest.approx(1.0) and p_out == pytest.approx(0.0)
    # larger signal uncertainty at zero offset must DECREASE the match probability
    p_lo = P.rv_match_prob([-84.0], [0.5], tol=delta, v_target=-84.0, sigma_sig=0.1)[0]
    p_hi = P.rv_match_prob([-84.0], [0.5], tol=delta, v_target=-84.0, sigma_sig=3.0)[0]
    assert p_hi < p_lo


def test_eirp_at_1kpc():
    # 4 pi (3.0857e19 m)^2 * 256e-26 W/m^2/Hz * 1e4 Hz = 3.06e20 W
    assert P.min_eirp_w(1.0, 256.0) == pytest.approx(3.063e20, rel=2e-3)


def test_membership_weight_shapes():
    c = F.horn_centres("mendez2025")["pos"]
    w = F.membership_weight([c.ra.deg, c.ra.deg, c.ra.deg + 1], [c.dec.deg, c.dec.deg + 0.5, c.dec.deg], c, "beam", 0)
    assert w[0] == pytest.approx(1.0) and w[1] == 0.0 and w[2] < 1e-6


def test_box_adql_uses_spatial_index():
    q = F.box_adql(F.query_centres()["pos"])
    assert "CONTAINS(POINT('ICRS', g.ra, g.dec), CIRCLE(" in q and "gaiadr4.gaia_source" in q
    assert "JOIN" not in q  # two-step query: no heavy all_source_rvs join in the spatial query
    q2 = F.rvs_by_ids_adql([1, 2, 3])
    assert "gaiadr4.all_source_rvs" in q2 and "source_id IN (1,2,3)" in q2 and "radial_velocity_sys" in q2


def test_merge_rvs_unique_and_left_join():
    stars = Table({"source_id": [1, 2, 3], "ra": [0.0, 1.0, 2.0]})
    rvs = Table({"source_id": [2, 1], "rv_chisq_pvalue": [0.5, 0.1],
                 "radial_velocity_sys": [-80.0, -84.0], "radial_velocity_sys_error": [1.0, 2.0]})
    m = F.merge_rvs(stars, rvs)
    assert list(m["source_id"]) == [1, 2, 3] and m["radial_velocity_sys"][0] == -84.0
    assert np.isnan(m["radial_velocity_sys"][2])
    dup = Table({"source_id": [1, 1], "rv_chisq_pvalue": [0.1, 0.2],
                 "radial_velocity_sys": [0.0, 0.0], "radial_velocity_sys_error": [1.0, 1.0]})
    with pytest.raises(ValueError):
        F.merge_rvs(stars, dup)


def test_propagate_matches_astropy_space_motion():
    """geometry_checks.propagate back-propagation vs astropy's apply_space_motion (independent)."""
    from research.gaia_dr4 import geometry_checks as G
    from astropy.time import Time
    ra, dec, plx, pmra, pmdec, vr, dt = 291.26, -26.95, 10.0, 12.0, -7.0, -30.0, 3000.0
    d = 1000.0 / plx / 1000.0  # kpc (plx mas)
    ra_e, dec_e, d_e = G.propagate(ra, dec, pmra, pmdec, vr, d, dt)
    sc = SkyCoord(ra * u.deg, dec * u.deg, distance=(1000.0 / plx) * u.pc,
                  pm_ra_cosdec=pmra * u.mas / u.yr, pm_dec=pmdec * u.mas / u.yr,
                  radial_velocity=vr * u.km / u.s, obstime=Time(2017.5, format='jyear'))
    back = sc.apply_space_motion(new_obstime=Time(2017.5 - dt, format='jyear'))
    # first-order propagation vs astropy's exact space motion: agreement to ~0.2 arcsec over 3000 yr
    assert back.ra.deg - float(ra_e) == pytest.approx(0, abs=5e-5)
    assert back.dec.deg - float(dec_e) == pytest.approx(0, abs=5e-5)
    assert back.distance.to(u.kpc).value - float(d_e) == pytest.approx(0, abs=2e-3)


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


def test_velocity_scenarios_match_printout_and_published_frequencies():
    from research.gaia_dr4 import lo_frame as LO
    fv = LO.frequency_versions()
    for k, v in fv.items():
        tol = C.V_HELIO_ERR if k == "mendez2025" else 0.01   # the adopted record keeps the published -84
        assert C.VELOCITY_SCENARIOS[k] == pytest.approx(v["v_helio_kms"], abs=tol)
        if v["published_mhz"] is not None:  # Kraus 1994, Ehman 1997, Mendez 2025 reproduced
            assert v["f_sky_mhz"] == pytest.approx(v["published_mhz"], abs=6e-4)


def _toy_stars(n=40, seed=3):
    rng = np.random.default_rng(seed)
    ra = 291.26 + rng.uniform(-0.1, 0.1, n)
    dec = -26.95 + rng.uniform(-0.3, 0.3, n)
    plx = rng.uniform(0.3, 12.0, n)
    err = plx * rng.uniform(0.01, 0.4, n)
    return SkyCoord(ra * u.deg, dec * u.deg), plx, err


def test_union_bounds_and_single_event_identity():
    sc, plx, err = _toy_stars()
    post = P.DistancePosterior(plx, err, zp=0.0)
    for w in C.REACTION_WINDOWS_YR:
        marg = []
        for i, ev in enumerate(C.EVENTS):
            ex, _ = P.ellipsoid_match_prob_exact(sc, post, ev, w, n_ev=256, rng=np.random.default_rng(100 + i))
            one = P.ellipsoid_union_prob(sc, post, [ev], w, n_ev=256, seed=100 + i)
            assert np.allclose(ex, one, atol=1e-12)
            marg.append(ex)
        marg = np.array(marg)
        un = P.ellipsoid_union_prob(sc, post, C.EVENTS, w, n_ev=256, seed=100)
        assert np.all(un >= marg.max(axis=0) - 1e-12) and np.all(un <= marg.sum(axis=0) + 1e-12)


def test_union_matches_brute_force_shared_distance_monte_carlo():
    # independent check: one distance draw per star shared by all six events, event draws independent
    sc, plx, err = _toy_stars(n=12, seed=5)
    hi = plx / err > P.HIGH_SNR
    sc, plx, err = sc[hi], plx[hi], err[hi]        # Gaussian-parallax stars: simple to sample exactly
    post = P.DistancePosterior(plx, err, zp=0.0)
    w, n_ev, n_d = 10.0, 128, 20000
    un = P.ellipsoid_union_prob(sc, post, C.EVENTS, w, n_ev=n_ev, seed=7)
    rng = np.random.default_rng(11)
    d = 1.0 / (plx[:, None] + err[:, None] * rng.standard_normal((plx.size, n_d)))
    hit_any = np.zeros_like(d, bool)
    for i, ev in enumerate(C.EVENTS):
        r2 = np.random.default_rng(7 + i)
        D = P.sample_event_distance(ev["dist"], n_ev, r2)
        t_e = ev["t_earth"] + ev["t_err"] * r2.standard_normal(n_ev)
        c = np.cos(sc.separation(SkyCoord(ev["ra"], ev["dec"])).rad)
        k = rng.integers(0, n_ev, d.shape)            # an independent event draw for every sample
        tau = P.ellipsoid_delay_years(d, D[k], c[:, None])
        lag = C.EVENT_YEAR - (t_e[k] + tau)
        hit_any |= (lag >= 0) & (lag <= w)
    mc = hit_any.mean(axis=1)
    assert np.allclose(un, mc, atol=0.02)


def test_parallax_treatments_follow_dr4_sign_convention():
    t = Table({"parallax": [2.0, 5.0], "parallax_error": [0.1, 0.2], "tentative_parallax_bias": [-0.05, np.nan]})
    p0, e0 = J.corrected_parallax(t, "none")
    p1, e1 = J.corrected_parallax(t, "dr4_bias")
    p2, e2 = J.corrected_parallax(t, "dr4_bias_syst")
    assert p1[0] == pytest.approx(2.05) and p1[1] == pytest.approx(5.0)   # bias = measured - true
    assert np.allclose(e1, e0) and e2[0] == pytest.approx(np.hypot(0.1, 0.05)) and e2[1] == pytest.approx(0.2)


def test_rv_classes():
    t = Table({"radial_velocity": [np.nan, 10.0, 10.0, 10.0, 10.0],
               "radial_velocity_error": [np.nan, 1.0, 1.0, 1.0, 1.0],
               "has_systemic_rv": ["false", "false", "true", "false", "false"],
               "rv_chisq_pvalue": [np.nan, 0.5, 0.001, 0.001, 0.001],
               "rv_renormalised_gof": [np.nan, 1.0, 9.0, 9.0, 9.0],
               "rv_nb_transits": [0, 20, 20, 20, 5]})
    assert list(J.rv_classes(t)) == [0, 1, 2, 3, 1]


def test_effective_rv_uses_systemic_velocity_where_published():
    """has_systemic_rv sources must use radial_velocity_sys, not gaia_source.radial_velocity
    (the two differ for nss_two_body_orbit origins; verified against the archive)."""
    t = Table({"radial_velocity": [0.0, 0.0, -84.0],
               "radial_velocity_error": [1.0, 1.0, 1.0],
               "has_systemic_rv": ["true", "false", "true"],
               "radial_velocity_sys": [-84.0, 10.0, np.nan],
               "radial_velocity_sys_error": [0.4, 1.0, np.nan],
               "radial_velocity_origin": ["nss_two_body_orbit", "all_source_rvs", "rvs_two_body_orbit"],
               "parallax": [2.0, 2.0, 2.0], "parallax_error": [0.05, 0.05, 0.05],
               "ra": [291.26] * 3, "dec": [-26.95] * 3})
    rv, rve = J.effective_rv(t)
    assert rv[0] == -84.0 and rve[0] == 0.4          # explicit systemic replaces catalogue value
    assert rv[1] == 0.0                              # no systemic solution: catalogue value
    assert rv[2] == -84.0                            # sys missing: catalogue fallback
    p = J.star_probabilities(t, n_mc=8)
    assert p["p_rv_barycentre_corrected"][0] > 0.6    # test sees the systemic velocity
    assert p["p_rv_barycentre_corrected"][1] < 1e-6   # catalogue-only source stays unmatched
    assert list(J.rv_classes(t)) == [2, 1, 2]


def test_rv_error_floor_is_explicit_and_removable():
    # flooring the stellar error widens the combined uncertainty (which also contains the
    # 1 km/s signal uncertainty), so the match probability at a fixed offset rises modestly
    p_floor = P.rv_match_prob([2.0], [0.1], tol=1.45, v_target=0.0)
    p_raw = P.rv_match_prob([2.0], [0.1], tol=1.45, v_target=0.0, floor=0.0)
    assert p_raw[0] < p_floor[0] < 0.5
    assert C.RV_ERROR_FLOOR_KMS == 0.5
    assert C.RV_TOLERANCES["barycentre_corrected"] == pytest.approx(C.CHANNEL_KMS / 2)
    assert C.FRAME_TOLERANCE_KMS == pytest.approx(np.hypot(C.V_HELIO_ERR, C.CHANNEL_KMS / 2))


def _variant_schemes():
    c = F.horn_centres("mendez2025")
    return {"x": {"pos": (c["pos"], "beam", 0.0), "neg": (c["neg"], "beam", 0.0)}}


def _variant_rows():
    c = F.horn_centres("mendez2025")
    n = 24
    return {"source_id": list(range(1, n + 1)), "ra": [c["pos"].ra.deg] * n, "dec": [c["pos"].dec.deg] * n,
            "parallax": np.geomspace(0.5, 12.0, n), "parallax_error": np.full(n, 0.02),
            "tentative_parallax_bias": np.full(n, -0.04),
            "radial_velocity": np.linspace(-90, -70, n), "radial_velocity_error": np.full(n, 0.8)}


def test_variant_joints_identical_when_computed_on_rv_subset_only():
    """Control-field mode (variant_rv_only) must give the same joint variant statistics as the
    full computation, because stars without an RV contribute zero to every joint statistic."""
    rows = _variant_rows()
    rows["radial_velocity"][0] = np.nan          # one non-RV star: subset path skips it
    tpos = Table(rows)
    tneg = Table({k: v[:0] for k, v in rows.items()})
    _, full = J.analyse({"pos": tpos, "neg": tneg}, _variant_schemes(), n_mc=64, variants=True)
    _, sub = J.analyse({"pos": tpos, "neg": tneg}, _variant_schemes(), n_mc=64, variants=True,
                       variant_rv_only=True)
    for key in full["x"]:
        if "__" in key and ("joint" in key or "max_joint" in key):
            assert sub["x"][key] == pytest.approx(full["x"][key], rel=1e-12, abs=1e-15), key
    # timing-only variant expectations are emitted only for the full computation
    assert "E_ell_w1__plx_none" in full["x"] and "E_ell_w1__plx_none" not in sub["x"]
    # every alternative treatment is present as a joint variant
    for tag in ("plx_none", "plx_dr4_bias_syst", "indep", "plx_cm_p20", "plx_cm_m20", "altev", "nofloor",
                "plx_infl_lo", "plx_infl_mid", "plx_infl_hi", "plx_horn_p", "plx_horn_m",
                "plx_grad_ra", "plx_grad_dec"):
        assert any(k.endswith("__" + tag) for k in sub["x"]), tag


def test_usable_rv_counts_use_effective_velocity():
    """A systemic-only source (catalogue RV missing, systemic present) counts as having an RV,
    and vice versa a catalogue RV without a usable uncertainty does not."""
    c = F.horn_centres("mendez2025")
    rows = {"source_id": [1, 2], "ra": [c["pos"].ra.deg] * 2, "dec": [c["pos"].dec.deg] * 2,
            "parallax": [2.0, 2.0], "parallax_error": [0.05, 0.05],
            "radial_velocity": [np.nan, -10.0], "radial_velocity_error": [np.nan, np.nan],
            "has_systemic_rv": ["true", "false"],
            "radial_velocity_sys": [-84.0, np.nan], "radial_velocity_sys_error": [1.0, np.nan]}
    tpos = Table(rows)
    tneg = tpos[:0]
    t, summ = J.analyse({"pos": tpos, "neg": tneg}, _variant_schemes(), n_mc=16)
    assert summ["x"]["n_eff_with_rv"] == pytest.approx(1.0)   # only the systemic source
    assert list(J.rv_classes(t)) == [2, 0]


def test_geometry_checks_report_full_propagation(tmp_path):
    """The geometry validation must separate radial/tangential shifts and recompute the union
    with the star propagated (distance and direction) to its emission epoch."""
    from research.gaia_dr4 import geometry_checks as G
    c = F.horn_centres("mendez2025")["pos"]
    n = 6
    rows = {"source_id": list(range(1, n + 1)), "ra": [c.ra.deg] * n, "dec": [c.dec.deg] * n,
            "parallax": [10.0, 5.0, 2.0, 1.0, 0.8, 0.5], "parallax_error": [0.01] * n,
            "tentative_parallax_bias": [0.0] * n,
            "radial_velocity": [-20.0] * n, "radial_velocity_error": [1.0] * n,
            "pmra": [5.0] * n, "pmdec": [-3.0] * n, "m_beam": [1.0] * n,
            "p_ell_any_w10": [0.9] * n, "p_rv_barycentre_corrected": [0.5] * n}
    p = tmp_path / "stars.csv"
    Table(rows).write(str(p), format="ascii.csv", overwrite=True)
    out = G.run(str(p), str(tmp_path))
    assert out["n_stars"] >= 1
    assert out["max_dtau_radial_yr"] >= 0 and out["max_dtau_tangential_yr"] >= 0
    eff = out["effect_on_statistics"]["w1"]
    assert "E_joint_contrib_after_full" in eff and "max_abs_dp_ell_full" in eff
    assert "E_joint_contrib_after" in eff  # radial-only remains available for comparison


def test_gaussian_dec_beam_variant():
    c = F.horn_centres("mendez2025")["pos"]
    w0 = F.membership_weight([c.ra.deg], [c.dec.deg], c, "beam_gdec", 0.0)[0]
    w_half = F.membership_weight([c.ra.deg], [c.dec.deg + C.BEAM_FWHM_DEC_ARCMIN / 120], c, "beam_gdec", 0.0)[0]
    assert w0 == pytest.approx(1.0) and w_half == pytest.approx(0.5, abs=1e-3)


def test_lo_diagnostics_excluded_row_and_robustness():
    from research.gaia_dr4 import lo_frame as LO
    d = LO.diagnostics(grid=np.arange(200.0, 320.01, 1.0))
    ex = d["excluded"]
    assert len(ex) == 1 and ex[0]["row"] == 14
    assert ex[0]["printed_mhz"] < min(ex[0]["previous_mhz"], ex[0]["next_mhz"])
    best = min(d["frames_all_rows"], key=lambda k: d["frames_all_rows"][k]["rms_khz"])
    assert best.startswith("GSR")                          # ranking unchanged with every row kept
    assert d["rotation_speed"]["baseline"]["chi2_per_dof"] < 1.5   # consistent with 1-kHz rounding



def test_velocity_unit_conversion_in_geometry_checks():
    from research.gaia_dr4 import geometry_checks as G
    # 1 km/s for 1 Myr is 1.0227 pc
    assert 1e6 * G.KMS_TO_KPC_PER_YR * 1e3 == pytest.approx(1.0227, rel=1e-3)
