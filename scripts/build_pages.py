#!/usr/bin/env python3
"""Generate the browse pages of the site from resources.yml.

Runs automatically before every `quarto render` / `quarto preview`
(it is the project's pre-render script), but can also be run by hand:

    python scripts/build_pages.py            # add --verbose to list rare tags

What it does
  1. Validates resources.yml (required fields, controlled vocabulary,
     URL format, duplicate URLs) and the archive removed_resources.yml
     (every entry needs `removed:` and `reason:`). On errors it stops
     with a clear message.
  2. Writes listing data to _generated/ (all.yml + one file per tag).
  3. Writes one page per tag to browse/<dimension>/<tag>.qmd, plus
     browse/index.qmd (an overview with counts).
  4. Writes _generated/sidebar.yml, which _quarto.yml loads, so that new
     tags and new dimensions appear in the sidebar automatically.

Everything in browse/ and _generated/ is generated: do not edit by hand.
"""

from __future__ import annotations

import difflib
import os
import re
import sys
import unicodedata
from collections import Counter, defaultdict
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
        "build_pages.py needs PyYAML. Install it with:\n"
        "    python3 -m venv .venv && .venv/bin/pip install -r requirements.txt"
    )

DATA_FILE = ROOT / "resources.yml"
REMOVED_FILE = ROOT / "removed_resources.yml"
GEN_DIR = ROOT / "_generated"
BROWSE_DIR = ROOT / "browse"

REQUIRED_FIELDS = ("title", "url")
REQUIRED_DIMENSIONS = ("type", "topic", "language")
SINGLE_VALUE_DIMENSIONS = ("type",)
TAG_DIMENSION = "tag"  # the free-form `tags:` field
KNOWN_FIELDS = {"title", "url", "description", "author", "tags"}
URL_RE = re.compile(r"^https?://[^\s/$.?#][^\s]*$", re.IGNORECASE)


# ----------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------

def slugify(text: str) -> str:
    text = text.replace("&", " and ").replace("/", " ")
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return text or "x"


def as_list(value) -> list[str]:
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        return [str(v).strip() for v in value if str(v).strip()]
    return [str(value).strip()] if str(value).strip() else []


def field_for(resource: dict, dim: str):
    """A dimension `topic` may be written as `topic:` or `topics:`."""
    for key in (dim, dim + "s"):
        if key in resource:
            return key, resource[key]
    return None, None


def write_if_changed(path: Path, text: str) -> None:
    """Write only when content changes (keeps `quarto preview` from looping)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return
    path.write_text(text, encoding="utf-8")


def dump_yaml(obj) -> str:
    return yaml.safe_dump(obj, sort_keys=False, allow_unicode=True, width=1000)


def norm_tag(tag: str) -> str:
    return re.sub(r"[\s_\-]+", "", tag).casefold()


def yaml_str(s: str) -> str:
    """Quote a string for use in YAML front matter."""
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


# ----------------------------------------------------------------------
# load + validate
# ----------------------------------------------------------------------

def load(path: Path = DATA_FILE):
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        sys.exit(f"ERROR: {path.name} is not valid YAML:\n{exc}")
    if not isinstance(data, dict) or "resources" not in data or "vocabulary" not in data:
        sys.exit(f"ERROR: {path.name} must contain `vocabulary:` and `resources:`")
    vocab = {k: as_list(v) for k, v in (data.get("vocabulary") or {}).items()}
    labels = data.get("labels") or {}
    resources = data.get("resources") or []
    return vocab, labels, resources


def validate(vocab: dict, resources: list, verbose: bool = False) -> tuple[list[dict], list[str], list[str]]:
    """Return (normalized resources, errors, warnings)."""
    errors: list[str] = []
    warnings: list[str] = []
    out: list[dict] = []
    seen_urls: dict[str, str] = {}

    for dim in REQUIRED_DIMENSIONS:
        if dim not in vocab:
            errors.append(f"vocabulary is missing the `{dim}` list")
    if TAG_DIMENSION in vocab:
        errors.append(f"`{TAG_DIMENSION}` is reserved for free-form tags; rename that vocabulary key")

    dim_fields = {dim: {dim, dim + "s"} for dim in vocab}
    all_known = KNOWN_FIELDS | set().union(*dim_fields.values()) if dim_fields else KNOWN_FIELDS

    for i, res in enumerate(resources, start=1):
        if not isinstance(res, dict):
            errors.append(f"resource #{i}: is not a block of `key: value` fields")
            continue
        label = f"resource #{i} ({res.get('title', 'no title')!r})"

        for f in REQUIRED_FIELDS:
            if not str(res.get(f) or "").strip():
                errors.append(f"{label}: missing `{f}`")

        url = str(res.get("url") or "").strip()
        if url and not URL_RE.match(url):
            errors.append(f"{label}: url does not look valid: {url}")
        if re.search(r"\.(md|qmd|rmd|ipynb)$", url, re.IGNORECASE):
            errors.append(
                f"{label}: Quarto treats urls ending in .md/.qmd/.Rmd/.ipynb as local files; "
                "link to the rendered page instead"
            )
        if url:
            key = url.rstrip("/").lower()
            if key in seen_urls:
                errors.append(f"{label}: duplicate url, already used by {seen_urls[key]!r}")
            seen_urls[key] = str(res.get("title"))

        unknown = set(res) - all_known
        for f in sorted(unknown):
            errors.append(
                f"{label}: unknown field `{f}` (if it is a new dimension, add `{f}:` under vocabulary)"
            )

        norm = {
            "title": str(res.get("title") or "").strip(),
            "url": url,
            "description": str(res.get("description") or "").strip(),
            "author": str(res.get("author") or "").strip(),
            "dims": {},
            "tags": as_list(res.get("tags")),
        }
        for dim, allowed in vocab.items():
            key, raw = field_for(res, dim)
            values = as_list(raw)
            if dim in REQUIRED_DIMENSIONS and not values:
                errors.append(f"{label}: missing `{dim if dim in SINGLE_VALUE_DIMENSIONS else dim + 's'}`")
            if dim in SINGLE_VALUE_DIMENSIONS and len(values) > 1:
                errors.append(f"{label}: `{dim}` must have exactly one value, got {values}")
            for v in values:
                if v not in allowed:
                    hint = [a for a in allowed if norm_tag(a) == norm_tag(v)] or \
                        difflib.get_close_matches(v, allowed, n=1, cutoff=0.75)
                    msg = f"{label}: {key} value {v!r} is not in vocabulary.{dim}"
                    if hint:
                        msg += f" (did you mean {hint[0]!r}?)"
                    else:
                        msg += f" (add it to vocabulary.{dim} if it is new)"
                    errors.append(msg)
            norm["dims"][dim] = values
        out.append(norm)

    # free-form tags: warn about near-duplicates, list singletons
    variants: dict[str, set[str]] = defaultdict(set)
    counts: Counter = Counter()
    for r in out:
        for t in r["tags"]:
            variants[norm_tag(t)].add(t)
            counts[t] += 1
    for forms in variants.values():
        if len(forms) > 1:
            warnings.append(f"tags that look like the same tag: {sorted(forms)} (pick one spelling)")
    singles = sorted(t for t, n in counts.items() if n == 1)
    if singles and verbose:
        warnings.append("tags used only once (fine, but check for typos): " + ", ".join(singles))
    elif singles:
        warnings.append(f"{len(singles)} tags are used only once; run "
                        "`python scripts/build_pages.py --verbose` to list them")

    return out, errors, warnings


def validate_removed(resources: list[dict], path: Path = REMOVED_FILE) -> tuple[list[str], list[str]]:
    """Check the archive of removed resources. Returns (errors, warnings)."""
    errors: list[str] = []
    warnings: list[str] = []
    if not path.exists():
        return errors, warnings
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        return [f"{path.name} is not valid YAML:\n{exc}"], warnings
    entries = data.get("removed") or []
    if not isinstance(entries, list):
        return [f"{path.name}: `removed:` must be a list of entries"], warnings
    live = {r["url"].rstrip("/").lower(): r["title"] for r in resources if r["url"]}
    date_re = re.compile(r"^\d{4}-\d{2}-\d{2}$")
    for i, e in enumerate(entries, start=1):
        if not isinstance(e, dict):
            errors.append(f"{path.name} entry #{i}: is not a block of `key: value` fields")
            continue
        label = f"{path.name} entry #{i} ({e.get('title', 'no title')!r})"
        if not str(e.get("title") or "").strip():
            errors.append(f"{label}: missing `title`")
        if not str(e.get("reason") or "").strip():
            errors.append(f"{label}: missing `reason` (why was it removed?)")
        removed = str(e.get("removed") or "").strip()
        if not removed:
            errors.append(f"{label}: missing `removed` date (YYYY-MM-DD)")
        elif not date_re.match(removed):
            errors.append(f"{label}: `removed` must be a date like 2026-12-11, got {removed!r}")
        url = str(e.get("url") or "").strip().rstrip("/").lower()
        if url and url in live:
            warnings.append(
                f"{label}: this url is also in resources.yml ({live[url]!r}). "
                "If it was re-added on purpose, delete it from the archive."
            )
    return errors, warnings


# ----------------------------------------------------------------------
# generate
# ----------------------------------------------------------------------

def listing_item(r: dict, vocab: dict) -> dict:
    categories: list[str] = []
    for dim in vocab:
        categories += r["dims"].get(dim, [])
    categories += r["tags"]
    seen: set[str] = set()
    categories = [c for c in categories if not (c in seen or seen.add(c))]
    item = {"title": r["title"], "path": r["url"]}
    if r["description"]:
        item["description"] = r["description"]
    if r["author"]:
        item["author"] = r["author"]
        item["subtitle"] = f"by {r['author']}"
    item["categories"] = categories
    item["type"] = ", ".join(r["dims"].get("type", []))
    item["language"] = ", ".join(r["dims"].get("language", []))
    return item


def page_qmd(title: str, subtitle: str, listing_file: str, n: int) -> str:
    return f"""---
title: {yaml_str(title)}
subtitle: {yaml_str(subtitle)}
listing:
  id: resources
  contents: ../../_generated/{listing_file}
  type: grid
  grid-columns: 2
  fields: [title, subtitle, categories, description]
  sort: "title"
  sort-ui: false
  filter-ui: true
  page-size: 100
  categories: false
---

<!-- Generated by scripts/build_pages.py from resources.yml. Do not edit. -->

{n} resource{'s' if n != 1 else ''}. Click a title to open the resource, or click a tag to see related ones.

::: {{#resources}}
:::
"""


def build(vocab: dict, labels: dict, resources: list[dict]) -> dict:
    # groups[dim][value] -> list of resources
    groups: dict[str, dict[str, list[dict]]] = {}
    for dim, allowed in vocab.items():
        groups[dim] = {v: [] for v in allowed}
        for r in resources:
            for v in r["dims"].get(dim, []):
                groups[dim].setdefault(v, []).append(r)
    tag_values = sorted({t for r in resources for t in r["tags"]}, key=str.casefold)
    groups[TAG_DIMENSION] = {t: [r for r in resources if t in r["tags"]] for t in tag_values}

    # start clean: browse/ and _generated/ are fully owned by this script
    expected: set[Path] = set()

    def emit(path: Path, text: str) -> None:
        write_if_changed(path, text)
        expected.add(path.resolve())

    emit(GEN_DIR / "all.yml", dump_yaml([listing_item(r, vocab) for r in resources]))

    sidebar_sections = []
    overview = [
        "---",
        'title: "Browse"',
        "---",
        "",
        "<!-- Generated by scripts/build_pages.py from resources.yml. Do not edit. -->",
        "",
        f"The collection holds **{len(resources)} resources**. "
        "Browse them by any of the groupings below, or see [all resources](../index.qmd).",
        "",
    ]

    for dim, values in groups.items():
        label = labels.get(dim) or f"By {dim}"
        entries = []
        overview += [f"## {label}", ""]
        for value, items in values.items():
            if not items:
                continue
            slug = slugify(value)
            listing_file = f"{dim}-{slug}.yml"
            emit(GEN_DIR / listing_file, dump_yaml([listing_item(r, vocab) for r in items]))
            emit(BROWSE_DIR / dim / f"{slug}.qmd",
                 page_qmd(value, label.replace("By ", "").capitalize(), listing_file, len(items)))
            entries.append({"href": f"browse/{dim}/{slug}.qmd", "text": f"{value} ({len(items)})"})
            overview.append(f"- [{value}]({dim}/{slug}.qmd) ({len(items)})")
        overview.append("")
        if entries:
            sidebar_sections.append({"section": label, "contents": entries})

    emit(BROWSE_DIR / "index.qmd", "\n".join(overview))

    sidebar = {
        "website": {
            "sidebar": {
                "style": "docked",
                "search": True,
                "collapse-level": 1,
                "contents": [
                    {"href": "index.qmd", "text": f"All resources ({len(resources)})"},
                    {"href": "browse/index.qmd", "text": "Browse overview"},
                    *sidebar_sections,
                ],
            }
        }
    }
    emit(GEN_DIR / "sidebar.yml",
         "# Generated by scripts/build_pages.py from resources.yml. Do not edit.\n" + dump_yaml(sidebar))

    # remove stale generated files (e.g. a tag that is no longer used)
    for base in (GEN_DIR, BROWSE_DIR):
        for p in sorted(base.rglob("*"), reverse=True):
            if p.is_file() and p.resolve() not in expected:
                p.unlink()
            elif p.is_dir() and not any(p.iterdir()):
                p.rmdir()

    return {dim: sum(1 for v in vals.values() if v) for dim, vals in groups.items()}


def main() -> int:
    vocab, labels, raw = load()
    verbose = "--verbose" in sys.argv or "-v" in sys.argv
    resources, errors, warnings = validate(vocab, raw, verbose)
    removed_errors, removed_warnings = validate_removed(resources)
    errors += removed_errors
    warnings += removed_warnings
    for w in warnings:
        print(f"  warning: {w}", file=sys.stderr)
    if errors:
        print(f"\nFound {len(errors)} problem(s) in resources.yml / removed_resources.yml:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        print("\nFix them and render again.", file=sys.stderr)
        return 1
    counts = build(vocab, labels, resources)
    summary = ", ".join(f"{n} {dim} pages" for dim, n in counts.items())
    print(f"build_pages: {len(resources)} resources -> {summary}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
