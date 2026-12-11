"""Do public ground-based spectroscopic surveys add radial velocities that Gaia DR4 lacks?

Queries each survey around both horns (VizieR ASU for RAVE DR6, APOGEE DR17, GALAH DR3, Gaia-ESO
DR5; the Data Central TAP service for GALAH DR4), cross-matches to the Gaia DR4 stars of the Wow!
query boxes, and counts survey stars inside the boxes that have no Gaia DR4 radial velocity.

  python -m research.gaia_dr4.rv_surveys --stars <wow_stars.csv> --out <dir>
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
from astropy.coordinates import SkyCoord
from astropy.table import Table
import astropy.units as u

from . import config as C
from . import fields as F
from . import joint as J

VIZIER = "https://vizier.cfa.harvard.edu/viz-bin/asu-tsv"
DATACENTRAL_TAP = "https://datacentral.org.au/vo/tap/sync"
SURVEYS = {  # name: (service, catalogue or table, reference)
    "RAVE DR6": ("vizier", "III/283", "Steinmetz et al. 2020"),
    "APOGEE DR17": ("vizier", "III/286", "Abdurro'uf et al. 2022"),
    "GALAH DR3": ("vizier", "J/MNRAS/506/150", "Buder et al. 2021"),
    "Gaia-ESO DR5": ("vizier", "J/A+A/666/A121", "Randich et al. 2022"),
    "GALAH DR4": ("tap", "galah_dr4.mainstartable", "Buder et al. 2025"),
}
MATCH_ARCSEC = 2.0


def _get(url: str, data: bytes | None = None) -> str:
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "gaia-schelling/1.0"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return r.read().decode("utf-8", "replace")


def _vizier_positions(cat: str, centre: SkyCoord, radius_arcmin: float) -> np.ndarray:
    q = {"-source": cat, "-c": f"{centre.ra.deg:.5f}{centre.dec.deg:+.5f}", "-c.eq": "J2000",
         "-c.r": f"{radius_arcmin:.1f}", "-c.u": "arcmin", "-out.max": "100000",
         "-out.add": "_RAJ,_DEJ", "-out.form": "mini"}
    txt = _get(VIZIER + "?" + urllib.parse.urlencode(q))
    if "Error=" in txt:
        raise RuntimeError(txt[txt.index("Error="):].splitlines()[0])
    pos = []
    for line in txt.splitlines():
        if not line or line.startswith("#"):
            continue
        f = line.split("\t")
        try:
            pos.append((float(f[0]), float(f[1])))
        except (ValueError, IndexError):
            continue
    return np.array(pos).reshape(-1, 2)


def _tap_positions(table: str, ra: tuple, dec: tuple) -> np.ndarray:
    adql = f"SELECT ra, dec FROM {table} WHERE ra BETWEEN {ra[0]} AND {ra[1]} AND dec BETWEEN {dec[0]} AND {dec[1]}"
    data = urllib.parse.urlencode({"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": adql}).encode()
    rows = list(csv.DictReader(io.StringIO(_get(DATACENTRAL_TAP, data))))
    return np.array([(float(r["ra"]), float(r["dec"])) for r in rows]).reshape(-1, 2)


def run(stars_csv: str, out_dir: str) -> dict:
    st = J.load_csv(Path(stars_csv))
    g = SkyCoord(np.asarray(st["ra"], float) * u.deg, np.asarray(st["dec"], float) * u.deg)
    has_rv = np.isfinite(np.asarray(st["radial_velocity"], float))
    m = np.asarray(st["m_beam"], float)
    centres = F.horn_centres(C.PRIMARY_LOCALISATION)
    # a circle that contains each query box
    radius = float(np.hypot(C.QUERY_HALF_RA_ARCMIN, C.QUERY_HALF_DEC_ARCMIN)) + 1.0
    ras = [c.ra.deg for c in centres.values()]
    decs = [c.dec.deg for c in centres.values()]
    pad = radius / 60.0 / np.cos(np.radians(np.mean(decs)))
    res = {"query_date_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "match_arcsec": MATCH_ARCSEC, "surveys": {}}
    for name, (svc, cat, ref) in SURVEYS.items():
        try:
            if svc == "vizier":
                pos = np.vstack([_vizier_positions(cat, c, radius) for c in centres.values()])
            else:
                pos = _tap_positions(cat, (min(ras) - pad, max(ras) + pad),
                                     (min(decs) - radius / 60, max(decs) + radius / 60))
        except Exception as e:  # noqa: BLE001 - recorded, not hidden
            res["surveys"][name] = {"catalogue": cat, "reference": ref, "error": str(e)}
            continue
        if len(pos):
            pos = np.unique(np.round(pos, 6), axis=0)
            c = SkyCoord(pos[:, 0] * u.deg, pos[:, 1] * u.deg)
            idx, sep, _ = c.match_to_catalog_sky(g)
            ok = sep < MATCH_ARCSEC * u.arcsec
            new = ok & ~has_rv[idx]
        else:
            ok = new = np.zeros(0, bool)
            idx = np.zeros(0, int)
        res["surveys"][name] = {"catalogue": cat, "reference": ref, "service": svc,
                                "n_survey_rows_near": int(len(pos)), "n_in_query_boxes": int(ok.sum()),
                                "n_with_gaia_rv": int((ok & ~new).sum()), "n_without_gaia_rv": int(new.sum()),
                                "beam_weight_in_boxes": float(m[idx][ok].sum()),
                                "beam_weight_without_gaia_rv": float(m[idx][new].sum())}
    s = res["surveys"].values()
    res["total_in_query_boxes"] = int(sum(v.get("n_in_query_boxes", 0) for v in s))
    res["total_without_gaia_rv"] = int(sum(v.get("n_without_gaia_rv", 0) for v in s))
    J.write_json(res, Path(out_dir) / "rv_surveys.json")
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stars", default="results/gaia_dr4/wow/wow_stars.csv")
    ap.add_argument("--out", default="results/gaia_dr4/rv_surveys")
    a = ap.parse_args(argv)
    r = run(a.stars, a.out)
    for k, v in r["surveys"].items():
        print(f"{k:14s} {v}")


if __name__ == "__main__":
    main()
