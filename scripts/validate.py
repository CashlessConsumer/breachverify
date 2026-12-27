#!/usr/bin/env python3
"""Validate BreachVerify repo consistency. Run in CI before build, and locally before push.

Checks:
  - data/claims.json required fields, unique slugs, page + watch files exist
  - no orphan pages / watch logs
  - no {{TOKEN}} placeholders left in pages
  - index.html #claims table rows and ItemList JSON-LD match claims.json (same order)
  - sitemap.xml, llms.txt, llms-full.txt carry every claim URL
  - relative href/src links in index, 404 and pages resolve to files
  - watch logs: valid entries, newest-first, valid coalesced range entries,
    and idempotent under scripts/coalesce_watch.py
  - no Google Fonts requests in shipped HTML
"""
import copy
import datetime as dt
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BASE = "https://breachverify.cashlessconsumer.in/"
REQUIRED_CLAIM_FIELDS = [
    "slug", "entity", "claim_date", "title", "claim", "level", "verdict",
    "page", "url", "watch", "status", "reviewed",
    "entity_html", "claim_html", "pill_class", "pill_text", "llms_summary",
]

errors: list[str] = []


def err(msg: str) -> None:
    errors.append(msg)


def parse_utc(s: str) -> dt.datetime:
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def main() -> int:
    sys.path.insert(0, str(REPO / "scripts"))
    import coalesce_watch as cw

    doc = json.loads((REPO / "data" / "claims.json").read_text(encoding="utf-8"))
    claims = doc.get("claims")
    if not isinstance(claims, list) or not claims:
        print("FAIL: data/claims.json has no claims[]")
        return 1

    slugs = []
    for i, c in enumerate(claims):
        for k in REQUIRED_CLAIM_FIELDS:
            if not c.get(k):
                err(f"claims[{i}] ({c.get('slug', '?')}) missing field: {k}")
        slug = c.get("slug", "")
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", slug):
            err(f"bad slug: {slug!r}")
        slugs.append(slug)
        if c.get("page") != f"pages/{slug}.html":
            err(f"{slug}: page field should be pages/{slug}.html, got {c.get('page')!r}")
        if c.get("watch") != f"data/{slug}-watch.json":
            err(f"{slug}: watch field should be data/{slug}-watch.json, got {c.get('watch')!r}")
        if c.get("url") != f"{BASE}pages/{slug}.html":
            err(f"{slug}: unexpected url {c.get('url')!r}")
        if c.get("level") not in {"L0", "L1", "L2", "L3", "L4", "L5"}:
            err(f"{slug}: level must be L0–L5, got {c.get('level')!r}")
        if c.get("country") != "IN":
            err(f"{slug}: country must be IN")
        if not (REPO / c.get("page", "")).exists():
            err(f"{slug}: missing page file {c.get('page')}")
        if not (REPO / c.get("watch", "")).exists():
            err(f"{slug}: missing watch file {c.get('watch')}")

    if len(set(slugs)) != len(slugs):
        err("duplicate slugs in claims.json")

    for p in sorted((REPO / "pages").glob("*.html")):
        if p.stem not in slugs:
            err(f"orphan page not in claims.json: pages/{p.name}")
    for p in sorted((REPO / "data").glob("*-watch.json")):
        if p.name not in {f"{s}-watch.json" for s in slugs}:
            err(f"orphan watch log not in claims.json: data/{p.name}")

    page_files = [REPO / "index.html", REPO / "404.html"] + sorted((REPO / "pages").glob("*.html"))
    for p in sorted((REPO / "pages").glob("*.html")):
        text = p.read_text(encoding="utf-8")
        if re.search(r"\{\{[A-Z0-9_]+\}\}", text):
            err(f"{p.relative_to(REPO)}: unresolved {{{{TOKEN}}}} placeholder")
        if "fonts.googleapis.com" in text or "fonts.gstatic.com" in text:
            err(f"{p.relative_to(REPO)}: external Google Fonts link present")

    # index.html table + ItemList
    index_html = (REPO / "index.html").read_text(encoding="utf-8")
    m = re.search(r'<tbody id="claims-body">(.*?)</tbody>', index_html, re.S)
    if not m:
        err("index.html: #claims-body tbody not found")
    else:
        row_slugs = re.findall(r'href="pages/([a-z0-9-]+)\.html"', m.group(1))
        if row_slugs != slugs:
            err(f"index.html table rows out of sync with claims.json (run scripts/build_surfaces.py): {row_slugs}")
    m = re.search(r'<script type="application/ld\+json">(\{[^\n]*"@type":"ItemList"[^\n]*\})</script>', index_html)
    if not m:
        err("index.html: ItemList JSON-LD not found")
    else:
        try:
            itemlist = json.loads(m.group(1))
            urls = [x.get("url") for x in itemlist.get("itemListElement", [])]
            expected = [c["url"] for c in claims]
            if urls != expected:
                err(f"index.html ItemList JSON-LD out of sync ({len(urls)} items, expected {len(expected)})")
        except json.JSONDecodeError as exc:
            err(f"index.html ItemList JSON-LD is not valid JSON: {exc}")

    # sitemap.xml
    try:
        tree = ET.parse(REPO / "sitemap.xml")
        ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        locs = [e.text for e in tree.getroot().findall("sm:url/sm:loc", ns)]
        expected = [BASE] + [c["url"] for c in claims]
        if set(locs) != set(expected):
            err(f"sitemap.xml URL set mismatch: missing={sorted(set(expected) - set(locs))} extra={sorted(set(locs) - set(expected))}")
        if len(locs) != len(expected):
            err("sitemap.xml has duplicate or extra <loc> entries")
    except ET.ParseError as exc:
        err(f"sitemap.xml parse error: {exc}")

    # llms surfaces
    llms_txt = (REPO / "llms.txt").read_text(encoding="utf-8")
    llms_full = (REPO / "llms-full.txt").read_text(encoding="utf-8")
    for c in claims:
        if c["url"] not in llms_txt:
            err(f"llms.txt missing {c['url']}")
        if c["url"] not in llms_full:
            err(f"llms-full.txt missing {c['url']}")

    # relative links resolve
    for p in page_files:
        text = p.read_text(encoding="utf-8")
        for attr in re.findall(r'(?:href|src)="([^"]+)"', text):
            if attr.startswith(("http://", "https://", "mailto:", "#", "data:", "tel:")):
                continue
            target_rel = attr.split("#", 1)[0].split("?", 1)[0]
            if not target_rel:
                continue
            if target_rel.startswith("/"):
                target = (REPO / target_rel.lstrip("/")).resolve()
            else:
                target = (p.parent / target_rel).resolve()
            if not target.exists():
                err(f"{p.relative_to(REPO)}: broken relative link {attr!r}")

    # watch logs
    for c in claims:
        slug = c["slug"]
        wp = REPO / c["watch"]
        try:
            wd = json.loads(wp.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            err(f"{slug} watch: invalid JSON: {exc}")
            continue
        entries = wd.get("entries")
        if not isinstance(entries, list) or not entries:
            err(f"{slug} watch: entries[] missing or empty")
            continue
        if wd.get("page") != c["url"]:
            err(f"{slug} watch: page field does not match claims.json url")
        prev = None
        for i, e in enumerate(entries):
            for k in ("utc", "ist", "status", "note"):
                if not e.get(k):
                    err(f"{slug} watch entry[{i}] missing {k}")
            try:
                when = parse_utc(e.get("utc", ""))
            except ValueError:
                err(f"{slug} watch entry[{i}] bad utc: {e.get('utc')!r}")
                continue
            if prev is not None and when > prev:
                err(f"{slug} watch entry[{i}] is newer than entry[{i-1}] — must be newest first")
            prev = when
            if e.get("from_utc"):
                try:
                    start = parse_utc(e["from_utc"])
                except ValueError:
                    err(f"{slug} watch entry[{i}] bad from_utc")
                    continue
                if start > when:
                    err(f"{slug} watch entry[{i}] from_utc is after utc")
                if not isinstance(e.get("checks"), int) or e["checks"] < 2:
                    err(f"{slug} watch entry[{i}] range entry needs checks >= 2")
                if not str(e.get("note", "")).startswith("Nothing new found from "):
                    err(f"{slug} watch entry[{i}] range note must start 'Nothing new found from '")
        merged, _, _ = cw.coalesce(copy.deepcopy(wd))
        if merged.get("entries") != entries:
            err(f"{slug} watch: uncoalesced no-change entries — run scripts/coalesce_watch.py {c['watch']}")

    if errors:
        print(f"FAIL — {len(errors)} problem(s):")
        for e in errors:
            print(f"  - {e}")
        return 1
    print(f"OK — {len(claims)} claims, {len(page_files)} HTML files, {len(claims)} watch logs validated.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
