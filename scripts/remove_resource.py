#!/usr/bin/env python3
"""Move a resource from resources.yml to the archive removed_resources.yml.

Usage
    python scripts/remove_resource.py "<title or url>" --reason "why it was removed"
    python scripts/remove_resource.py "<title or url>" --reason "..." --dry-run

The resource is found by URL (exact) or by title (case-insensitive; an exact
title wins, otherwise a unique partial match). Its block is cut from
resources.yml as plain text, so comments and formatting elsewhere are kept,
and appended to removed_resources.yml with today's date and the reason.

Nothing is written unless both files are still valid YAML afterwards.
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

try:
    import yaml
except ImportError:  # fall back to the project virtualenv, if there is one
    venv_python = ROOT / ".venv" / "bin" / "python"
    in_venv = Path(sys.prefix).resolve() == (ROOT / ".venv").resolve()
    if venv_python.exists() and not in_venv:
        os.execv(str(venv_python), [str(venv_python), *sys.argv])
    sys.exit(
        "remove_resource.py needs PyYAML. Install it with:\n"
        "    python3 -m venv .venv && .venv/bin/pip install -r requirements.txt"
    )

RESOURCES = ROOT / "resources.yml"
REMOVED = ROOT / "removed_resources.yml"
START_RE = re.compile(r"^(\s*)- title:")

REMOVED_HEADER = """# Archive of resources removed from the site. See resources.yml / README.
removed:
"""


def find_blocks(lines: list[str]) -> list[tuple[int, int]]:
    """Return (start, end) line ranges of each `- title:` block (end exclusive)."""
    blocks = []
    i = 0
    while i < len(lines):
        m = START_RE.match(lines[i])
        if not m:
            i += 1
            continue
        indent = len(m.group(1))
        j = i + 1
        while j < len(lines):
            line = lines[j]
            stripped = line.strip()
            if stripped:
                cur = len(line) - len(line.lstrip())
                if cur < indent or (cur == indent and (stripped.startswith("-") or stripped.startswith("#"))):
                    break
            j += 1
        end = j
        while end > i + 1 and not lines[end - 1].strip():  # drop trailing blank lines
            end -= 1
        blocks.append((i, end))
        i = j
    return blocks


def block_info(lines: list[str], start: int, end: int) -> dict:
    text = "".join(lines[start:end])
    indent = len(lines[start]) - len(lines[start].lstrip())
    dedented = "".join(l[indent:] if len(l) >= indent else l for l in lines[start:end])
    try:
        data = yaml.safe_load(dedented)[0]
    except Exception:  # noqa: BLE001 - fall back to a crude parse
        data = {}
    if not isinstance(data, dict):
        data = {}
    return {"start": start, "end": end, "indent": indent, "text": text,
            "title": str(data.get("title", "")), "url": str(data.get("url", ""))}


def choose(blocks: list[dict], query: str) -> dict:
    q = query.strip()
    qn = q.rstrip("/").lower()
    by_url = [b for b in blocks if b["url"] and b["url"].rstrip("/").lower() == qn]
    if len(by_url) == 1:
        return by_url[0]
    exact = [b for b in blocks if b["title"].casefold() == q.casefold()]
    if len(exact) == 1:
        return exact[0]
    partial = [b for b in blocks if q.casefold() in b["title"].casefold()]
    if len(partial) == 1:
        return partial[0]
    if not partial:
        sys.exit(f"No resource matches {query!r}. Use the exact title or the url.")
    listing = "\n".join(f"  - {b['title']}  ({b['url']})" for b in partial)
    sys.exit(f"{len(partial)} resources match {query!r}; be more specific:\n{listing}")


def yaml_quote(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Move a resource to removed_resources.yml.")
    ap.add_argument("query", help="the resource's url, exact title, or a unique part of the title")
    ap.add_argument("--reason", required=True, help="why it is removed (kept in the archive)")
    ap.add_argument("--date", default=dt.date.today().isoformat(), help="removal date (default: today)")
    ap.add_argument("--dry-run", action="store_true", help="show what would change, write nothing")
    args = ap.parse_args(argv)

    if not args.reason.strip():
        sys.exit("--reason must not be empty.")
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", args.date):
        sys.exit("--date must look like 2026-12-11.")

    lines = RESOURCES.read_text(encoding="utf-8").splitlines(keepends=True)
    blocks = [block_info(lines, s, e) for s, e in find_blocks(lines)]
    target = choose(blocks, args.query)

    # remove the block (and one blank line after it, if any)
    cut_end = target["end"]
    if cut_end < len(lines) and not lines[cut_end].strip():
        cut_end += 1
    new_resources = "".join(lines[: target["start"]] + lines[cut_end:])

    # re-indent the block to 2 spaces for the archive and add the two fields
    ind = target["indent"]
    moved = [("  " + l[ind:]) if l.strip() else "\n" for l in target["text"].splitlines(keepends=True)]
    if moved and not moved[-1].endswith("\n"):
        moved[-1] += "\n"
    moved += [f"    removed: {args.date}\n", f"    reason: {yaml_quote(args.reason.strip())}\n"]

    old_removed = REMOVED.read_text(encoding="utf-8") if REMOVED.exists() else REMOVED_HEADER
    new_removed = old_removed.rstrip("\n") + "\n\n" + "".join(moved)

    # safety: both files must still parse, with one resource fewer / one entry more
    try:
        before = yaml.safe_load("".join(lines))
        after = yaml.safe_load(new_resources)
        arch_before = yaml.safe_load(old_removed) or {}
        arch_after = yaml.safe_load(new_removed) or {}
        assert len(after["resources"]) == len(before["resources"]) - 1
        assert len(arch_after.get("removed") or []) == len(arch_before.get("removed") or []) + 1
    except Exception as exc:  # noqa: BLE001
        sys.exit(f"Could not move the resource safely ({exc}). Please move the block by hand.")

    print(f"Removing: {target['title']}\n  url:    {target['url']}\n  reason: {args.reason.strip()}")
    if args.dry_run:
        print("\n--dry-run: this block would be added to removed_resources.yml:\n")
        print("".join(moved))
        return 0
    RESOURCES.write_text(new_resources, encoding="utf-8")
    REMOVED.write_text(new_removed, encoding="utf-8")
    print("Done. Commit both resources.yml and removed_resources.yml.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
