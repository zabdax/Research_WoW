"""Generate the manuscript figures from the gaia-schelling pipeline outputs.

  --wow-field DIR   artifact "wow-field"   (frame_test.json, wow/wow_stars.csv)
  --summary DIR     artifact "summary"     (summary_vs_controls.json, for the p-values)
  --controls DIR    the controls-N artifacts of the control run (any depth; *.jsonl)

Writes figures/lo_fit.pdf, figures/controls.pdf and figures/rv_distance.pdf. No value is typed
here: data come from the printout (research.gaia_dr4.lo_frame) and the pipeline outputs, and
the reference lines come from research.gaia_dr4.config.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from research.gaia_dr4 import config as C  # noqa: E402

# Reference categorical palette (slots 1-3, validated for CVD separation on white);
# contrast is below 3:1 for slots 2-3, so every coloured element is also labelled directly.
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update({
    "font.size": 8, "axes.labelsize": 8, "xtick.labelsize": 7, "ytick.labelsize": 7,
    "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "text.color": INK, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "lines.linewidth": 1.5, "savefig.bbox": "tight", "savefig.pad_inches": 0.02,
    "pdf.fonttype": 42,
})
COL = 3.4  # AASTeX single-column width (in)


def fig_lo(out: Path) -> None:
    from research.gaia_dr4 import lo_frame as LO
    d = LO.load()
    fit = LO.fit_all()
    frames = LO.candidate_frames()
    lo = d["lo_mhz"]
    t_h = (d["mjd_utc"] - np.floor(d["mjd_utc"][0])) * 24.0  # UT hours
    keep = np.ones(lo.size, bool)
    keep[fit["excluded_rows"]] = False
    show = [("barycentric_only", "Barycentric", BLUE),
            ("LSR_Schoenrich2010", "LSR", ORANGE),
            ("GSR_IAU1964_250", "GSR (IAU 1964)", AQUA)]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(COL, 3.6), sharex=True,
                                 gridspec_kw={"height_ratios": [1.3, 1], "hspace": 0.08})
    a1.plot(t_h[keep], lo[keep] * 1e3 - 120e3, "o", ms=3, mfc="white", mec=INK, mew=0.8, zorder=3)
    a1.plot(t_h[~keep], lo[~keep] * 1e3 - 120e3, "x", ms=4, color=INK2, zorder=3)
    for key, lab, col in show:
        proj = LO.observer_projection(d, frames[key][0])
        model = fit["frames"][key]["fitted_f2LOc_mhz"] + d["f0_mhz"] * proj / LO.C_KMS
        rms = fit["frames"][key]["rms_resid_khz"]
        a1.plot(t_h, model * 1e3 - 120e3, color=col, label=f"{lab}, rms {rms:.2f} kHz")
        resid = (lo - model) * 1e3
        a2.plot(t_h[keep], resid[keep], color=col)
    peak = t_h[LO.PEAK_ROW]
    for a in (a1, a2):
        a.axvline(peak, color=INK2, lw=0.8, ls=(0, (3, 2)))
    a1.text(peak, a1.get_ylim()[1], " Wow! peak", color=INK2, fontsize=6.5, va="top")
    a2.axhline(0, color=INK2, lw=0.8)
    a1.legend(loc="upper left", fontsize=6.5, frameon=False, handlelength=1.5)
    a1.set_ylabel(r"$f_{\rm 2LO}-120$ MHz (kHz)")
    a2.set_ylabel("Residual (kHz)")
    a2.set_xlabel("UT on 1977 August 16 (h)")
    a2.set_xlim(t_h[0] - 0.005, t_h[-1] + 0.005)
    fig.savefig(out)
    plt.close(fig)


def _controls(cdir: Path) -> list[dict]:
    recs = []
    for f in sorted(cdir.rglob("*.jsonl")):
        recs += [json.loads(line) for line in f.read_text().splitlines() if line.strip()]
    return [r for r in recs if "summary" in r]


def fig_controls(out: Path, wow: dict, ctl: list[dict], summ: dict) -> None:
    floor = 1e-8
    panels = [("E_rv_barycentre_corrected", r"Velocity match, $\pm$%.2f km s$^{-1}$" % C.RV_TOLERANCES["barycentre_corrected"], False),
              ("E_ell_w10", "Ellipsoid, %d yr window" % max(C.REACTION_WINDOWS_YR), False),
              ("E_joint_barycentre_corrected_w10", "Joint, %d yr window" % max(C.REACTION_WINDOWS_YR), True),
              ("max_joint_barycentre_corrected_w10", "Largest single-star joint, %d yr" % max(C.REACTION_WINDOWS_YR), True)]
    fig, axs = plt.subplots(1, 4, figsize=(7.1, 1.9), gridspec_kw={"wspace": 0.35})
    for a, (key, title, logx) in zip(axs, panels):
        v = np.array([r["summary"]["beam"][key] for r in ctl], float)
        w = float(wow["summary"]["beam"][key])
        if logx:
            v, w = np.log10(np.clip(v, floor, None)), np.log10(max(w, floor))
        a.hist(v, bins=30, color=BLUE, edgecolor="white", linewidth=0.5)
        a.axvline(w, color=INK, lw=1.5)
        p = summ["metrics"][f"beam:{key}"]["p_value_ge"]
        x0, x1 = a.get_xlim()
        right = w < x0 + 0.6 * (x1 - x0)
        a.text(w, a.get_ylim()[1] * 0.97, (" Wow!\n p = %.2f" if right else "Wow! \np = %.2f ") % p,
               color=INK, fontsize=6.5, va="top", ha="left" if right else "right",
               bbox=dict(fc="white", ec="none", pad=0.5))
        a.set_title(title, fontsize=7.5, color=INK)
        a.set_xlabel(("log$_{10}$ " if logx else "") + "expected stars" if "max_" not in key
                     else "log$_{10}$ probability")
        a.grid(axis="x", visible=False)
    axs[0].set_ylabel("Control fields")
    fig.savefig(out)
    plt.close(fig)


def fig_rv(out: Path, stars_csv: Path) -> None:
    from astropy.table import Table
    t = Table.read(str(stars_csv), format="ascii.csv")
    rv = np.asarray(t["radial_velocity"], float)
    m = np.asarray(t["m_beam"], float)
    sel = np.isfinite(rv) & (m > 0.5)
    dpc = np.asarray(t["d_med_kpc"], float)[sel] * 1e3
    rv = rv[sel]
    pell = np.asarray(t["p_ell_any_w10"], float)[sel]
    fig, a = plt.subplots(figsize=(COL, 2.6))
    tol, orb = C.RV_TOLERANCES["barycentre_corrected"], C.RV_TOLERANCES["planet_orbit_uncorrected"]
    v1, v2 = C.VELOCITY_SCENARIOS["mendez2025"], C.VELOCITY_SCENARIOS["software_zero_point"]
    a.axhspan(v1 - orb, v1 + orb, color=GRID, lw=0, zorder=0)
    a.axhspan(v1 - tol, v1 + tol, color=BLUE, alpha=0.85, lw=0, zorder=1)
    a.axhspan(v2 - tol, v2 + tol, color=ORANGE, alpha=0.85, lw=0, zorder=1)
    a.scatter(dpc, rv, s=5, c=INK2, lw=0, alpha=0.6, zorder=2)
    hi = pell > 0.5
    a.scatter(dpc[hi], rv[hi], s=14, facecolor=AQUA, edgecolor="white", lw=0.6, zorder=3)
    a.set_xscale("log")
    lo_y, hi_y = np.percentile(rv, [1, 99])
    pad = 0.15 * (hi_y - lo_y)
    lo_y, hi_y = min(lo_y, v2 - orb) - pad, max(hi_y, v1 + orb) + pad
    a.set_ylim(lo_y, hi_y)
    n_off = int(np.sum((rv < lo_y) | (rv > hi_y)))
    a.text(0.99, 0.02, f"{n_off} of {rv.size} stars off scale", transform=a.transAxes,
           ha="right", va="bottom", fontsize=6, color=INK2)
    xr = a.get_xlim()[1]
    a.text(xr, v1 + tol, ("%.1f km s$^{-1}$" % v1).replace("-", "\u2212", 1), color=INK, fontsize=6.5, ha="right", va="bottom")
    a.text(xr, v2 - tol, ("%.1f km s$^{-1}$" % v2).replace("-", "\u2212", 1), color=INK, fontsize=6.5, ha="right", va="top")
    a.text(a.get_xlim()[0] * 1.05, v1 + orb, "orbital-motion tolerance", color=INK2, fontsize=6, va="bottom")
    if hi.any():
        i = int(np.argmax(np.where(hi, dpc, -1)))
        a.annotate(r"$P_{\rm ell}>0.5$", (dpc[i], rv[i]), xytext=(6, 6), textcoords="offset points",
                   fontsize=6.5, color=INK)
    a.set_xlabel("Distance (pc)")
    a.set_ylabel("Gaia DR4 radial velocity (km s$^{-1}$)")
    fig.savefig(out)
    plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--wow-field", required=True)
    ap.add_argument("--summary", required=True)
    ap.add_argument("--controls", required=True)
    a = ap.parse_args(argv)
    wf, outdir = Path(a.wow_field), Path(__file__).parent / "figures"
    outdir.mkdir(exist_ok=True)
    wow = json.loads((wf / "wow" / "wow_summary.json").read_text())
    summ = json.loads((Path(a.summary) / "summary_vs_controls.json").read_text())
    ctl = _controls(Path(a.controls))
    if len(ctl) != summ["n_controls"]:
        raise SystemExit(f"found {len(ctl)} control records, summary has {summ['n_controls']}")
    fig_lo(outdir / "lo_fit.pdf")
    fig_controls(outdir / "controls.pdf", wow, ctl, summ)
    fig_rv(outdir / "rv_distance.pdf", wf / "wow" / "wow_stars.csv")
    print("wrote", ", ".join(p.name for p in sorted(outdir.glob("*.pdf"))))


if __name__ == "__main__":
    main()
