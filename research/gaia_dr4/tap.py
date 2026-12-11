"""Minimal asynchronous TAP client for the ESA Gaia archive (stdlib only).

Synchronous queries time out under load; async jobs do not. Every result is
written next to a JSON provenance record holding the exact ADQL, endpoint,
job URL and retrieval time.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ESA_TAP = "https://gea.esac.esa.int/tap-server/tap"
UA = {"User-Agent": "wow-schelling-pipeline/0.1 (research; contact via repository)"}


def _post(url: str, data: dict, timeout: float = 120) -> urllib.request.addinfourl:
    req = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode(), headers=UA)
    opener = urllib.request.build_opener(_NoRedirect())
    return opener.open(req, timeout=timeout)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):  # keep the 303 so we can read Location
        return None


def _get(url: str, timeout: float = 300) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()


def submit(adql: str, endpoint: str = ESA_TAP) -> str:
    """Submit an async job and return its URL."""
    data = {"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "PHASE": "RUN", "MAXREC": "3000000", "QUERY": adql}
    try:
        r = _post(endpoint + "/async", data)
        loc = r.headers.get("Location")
    except urllib.error.HTTPError as e:  # 303 surfaces as HTTPError with NoRedirect
        if e.code in (301, 302, 303):
            loc = e.headers.get("Location")
        else:
            raise
    if not loc:
        raise RuntimeError("TAP server returned no job location")
    return loc


def run_query(adql: str, out_csv: Path, endpoint: str = ESA_TAP, poll_s: float = 5.0,
              max_wait_s: float = 1800.0, retries: int = 3) -> Path:
    """Run ``adql`` asynchronously and save CSV plus ``<out>.provenance.json``."""
    out_csv = Path(out_csv)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    last_err = None
    for attempt in range(1, retries + 1):
        try:
            job = submit(adql, endpoint)
            t0 = time.time()
            while True:
                phase = _get(job + "/phase", timeout=60).decode().strip()
                if phase == "COMPLETED":
                    break
                if phase in ("ERROR", "ABORTED"):
                    err = _get(job + "/error", timeout=60).decode(errors="replace")[:2000]
                    raise RuntimeError(f"TAP job {phase}: {err}")
                if time.time() - t0 > max_wait_s:
                    raise TimeoutError(f"TAP job exceeded {max_wait_s}s")
                time.sleep(poll_s)
            out_csv.write_bytes(_get(job + "/results/result"))
            prov = {"endpoint": endpoint, "job": job, "adql": adql, "attempt": attempt,
                    "retrieved_utc": datetime.now(timezone.utc).isoformat(),
                    "n_bytes": out_csv.stat().st_size}
            out_csv.with_suffix(".provenance.json").write_text(json.dumps(prov, indent=2))
            return out_csv
        except Exception as e:  # network or server failure: back off and retry
            last_err = e
            time.sleep(min(60, 10 * attempt))
    raise RuntimeError(f"query failed after {retries} attempts: {last_err}")
