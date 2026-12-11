#!/usr/bin/env python3
"""Check that every URL listed in resources.yml is still reachable.

Usage
    python scripts/check_links.py [--file resources.yml] [--out link-check]
                                  [--timeout 15] [--workers 8]

Writes two files to the output folder (default: link-check/):
    link_check_YYYY-MM-DD.md   readable report of the links that need attention
    link_check_YYYY-MM-DD.csv  every link with its result

Each link gets one of these statuses:
    ok      reachable (2xx, possibly after redirects)
    broken  not found / gone / server error / DNS or connection failure / timeout
    check   the site refused an automated request (401, 403, 429, ...);
            often fine in a browser, but worth a manual look
A link is also flagged as "moved" when it redirects to a different domain.

Exit code: 0 if no link is broken, 1 otherwise (so CI can react).

From Python:
    from check_links import check_links
    results = check_links("resources.yml")
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent

try:
    import requests
    import yaml
except ImportError:  # fall back to the project virtualenv, if there is one
    venv_python = ROOT / ".venv" / "bin" / "python"
    in_venv = Path(sys.prefix).resolve() == (ROOT / ".venv").resolve()
    if venv_python.exists() and not in_venv:
        os.execv(str(venv_python), [str(venv_python), *sys.argv])
    sys.exit(
        "check_links.py needs requests and PyYAML. Install them with:\n"
        "    python3 -m venv .venv && .venv/bin/pip install -r requirements.txt"
    )

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/130.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9,it;q=0.8",
}
BLOCKED_CODES = {401, 403, 406, 429, 999}  # usually bot protection, not a dead link
# Cookie-consent interstitials (e.g. YouTube in the EU) are not real moves.
CONSENT_HOSTS = {"consent.youtube.com", "consent.google.com"}


def load_urls(path: Path) -> list[dict]:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    out = []
    for res in data.get("resources") or []:
        if isinstance(res, dict) and res.get("url"):
            out.append({"title": str(res.get("title", "")), "url": str(res["url"]).strip()})
    return out


def _domain(url: str) -> str:
    host = urlparse(url).hostname or ""
    return host[4:] if host.startswith("www.") else host


def _request(session, method: str, url: str, timeout: float):
    kwargs = {"timeout": timeout, "allow_redirects": True, "headers": HEADERS}
    if method == "GET":
        kwargs["stream"] = True  # don't download whole PDFs
    resp = session.request(method, url, **kwargs)
    resp.close()
    return resp


def check_one(item: dict, timeout: float = 15.0, retries: int = 1) -> dict:
    url = item["url"]
    result = {**item, "status": "", "code": "", "final_url": "", "moved": False, "error": ""}
    session = requests.Session()
    last_exc: Exception | None = None

    for attempt in range(retries + 1):
        try:
            resp = _request(session, "HEAD", url, timeout)
            # Many servers mishandle HEAD: retry with GET on any error code.
            if resp.status_code >= 400:
                resp = _request(session, "GET", url, timeout)
            code = resp.status_code
            result["code"] = code
            result["final_url"] = resp.url
            final_host = urlparse(resp.url).hostname or ""
            result["moved"] = final_host not in CONSENT_HOSTS and _domain(resp.url) != _domain(url)
            if code < 400:
                result["status"] = "ok"
            elif code in BLOCKED_CODES:
                result["status"] = "check"
                result["error"] = f"HTTP {code} (site may block automated requests)"
            else:
                result["status"] = "broken"
                result["error"] = f"HTTP {code}"
            return result
        except requests.exceptions.SSLError as exc:
            result.update(status="broken", error=f"SSL error: {_short(exc)}")
            return result
        except requests.exceptions.ConnectionError as exc:
            last_exc = exc
            msg = str(exc)
            if "NameResolutionError" in msg or "Name or service not known" in msg or "nodename nor servname" in msg:
                result.update(status="broken", error="domain not found (DNS)")
                return result
        except requests.exceptions.Timeout as exc:
            last_exc = exc
        except requests.exceptions.RequestException as exc:
            result.update(status="broken", error=_short(exc))
            return result
        if attempt < retries:
            time.sleep(2)

    kind = "timeout" if isinstance(last_exc, requests.exceptions.Timeout) else "connection error"
    result.update(status="broken", error=f"{kind}: {_short(last_exc)}")
    return result


def _short(exc: Exception | None, n: int = 160) -> str:
    s = str(exc or "").replace("\n", " ")
    return s if len(s) <= n else s[: n - 1] + "…"


def check_links(path: str | Path = ROOT / "resources.yml", timeout: float = 15.0,
                workers: int = 8, progress: bool = False) -> list[dict]:
    """Check all URLs in a resources file; return one dict per URL."""
    items = load_urls(Path(path))
    results: list[dict] = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for i, res in enumerate(pool.map(lambda it: check_one(it, timeout), items), start=1):
            results.append(res)
            if progress:
                mark = {"ok": ".", "check": "?", "broken": "X"}[res["status"]]
                print(mark, end="" if i % 60 else "\n", flush=True)
    if progress:
        print()
    return results


def _md_escape(s: str) -> str:
    return str(s).replace("|", "\\|")


def write_reports(results: list[dict], out_dir: Path, today: str) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / f"link_check_{today}.csv"
    md_path = out_dir / f"link_check_{today}.md"

    fields = ["status", "code", "title", "url", "final_url", "moved", "error"]
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in sorted(results, key=lambda r: (r["status"] != "broken", r["status"], r["title"].lower())):
            w.writerow(r)

    broken = [r for r in results if r["status"] == "broken"]
    check = [r for r in results if r["status"] == "check"]
    moved = [r for r in results if r["status"] == "ok" and r["moved"]]
    ok = [r for r in results if r["status"] == "ok"]

    lines = [
        f"# Link check — {today}",
        "",
        f"Checked **{len(results)}** links: **{len(ok)} ok**, **{len(broken)} broken**, "
        f"**{len(check)} to check manually**, {len(moved)} moved to another domain.",
        "",
    ]

    def table(title: str, rows: list[dict], note: str, show_final: bool = False) -> None:
        lines.extend([f"## {title} ({len(rows)})", "", note, ""])
        if not rows:
            lines.extend(["None.", ""])
            return
        if show_final:
            lines.extend(["| Title | URL | Now redirects to |", "|---|---|---|"])
            for r in rows:
                lines.append(f"| {_md_escape(r['title'])} | {_md_escape(r['url'])} | {_md_escape(r['final_url'])} |")
        else:
            lines.extend(["| Title | URL | Problem |", "|---|---|---|"])
            for r in rows:
                lines.append(f"| {_md_escape(r['title'])} | {_md_escape(r['url'])} | {_md_escape(r['error'])} |")
        lines.append("")

    table("Broken", broken,
          "Not reachable: find the new link and update `resources.yml`, or archive the resource with\n"
          "`python scripts/remove_resource.py \"<title or url>\" --reason \"Link dead (...) on <date>\"`.")
    table("Check manually", check, "The site refused an automated request. Open these in a browser: they are often fine.")
    table("Moved", moved, "Reachable, but redirected to a different domain. Consider updating the URL.", show_final=True)

    md_path.write_text("\n".join(lines), encoding="utf-8")
    return md_path, csv_path


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Check that all resource URLs are reachable.")
    ap.add_argument("--file", default=str(ROOT / "resources.yml"), help="resources file (default: resources.yml)")
    ap.add_argument("--out", default=str(ROOT / "link-check"), help="output folder (default: link-check/)")
    ap.add_argument("--timeout", type=float, default=15.0, help="seconds per request (default: 15)")
    ap.add_argument("--workers", type=int, default=8, help="parallel requests (default: 8)")
    args = ap.parse_args(argv)

    print(f"Checking links in {args.file} …")
    results = check_links(args.file, timeout=args.timeout, workers=args.workers, progress=True)
    today = dt.date.today().isoformat()
    md_path, csv_path = write_reports(results, Path(args.out), today)

    n = {s: sum(r["status"] == s for r in results) for s in ("ok", "broken", "check")}
    moved = sum(r["status"] == "ok" and r["moved"] for r in results)
    print(f"{len(results)} links: {n['ok']} ok, {n['broken']} broken, {n['check']} to check manually, {moved} moved")
    for r in results:
        if r["status"] == "broken":
            print(f"  BROKEN  {r['title']}: {r['url']}  ({r['error']})")
    print(f"Report: {md_path}\nCSV:    {csv_path}")
    return 1 if n["broken"] else 0


if __name__ == "__main__":
    sys.exit(main())
