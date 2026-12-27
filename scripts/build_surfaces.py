#!/usr/bin/env python3
"""Regenerate BreachVerify's derived surfaces from data/claims.json.

Single source of truth: data/claims.json. Generated files:
  - index.html        #claims-body table rows + ItemList JSON-LD
  - sitemap.xml       all pages, lastmod from each page's dateModified
  - llms.txt          bullet list between <!-- claims:start --> / <!-- claims:end -->

Usage:
  python3 scripts/build_surfaces.py            # write updates
  python3 scripts/build_surfaces.py --check    # exit 1 if any surface is stale (CI)
"""
import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BASE = "https://breachverify.cashlessconsumer.in/"

ROW_TPL = """            <tr>
              <td class="mono">{claim_date}</td>
              <td>{entity_html}</td>
              <td>{claim_html}</td>
              <td><span class="pill {pill_class}">{pill_text}</span></td>
              <td><a href="pages/{slug}.html">Verification →</a></td>
            </tr>"""

DATE_MODIFIED = re.compile(r'"dateModified"\s*:\s*"(\d{4}-\d{2}-\d{2})')


def load_claims(repo: Path = REPO) -> dict:
    return json.loads((repo / "data" / "claims.json").read_text(encoding="utf-8"))


def page_lastmod(repo: Path, claim: dict) -> str:
    page = repo / claim["page"]
    if page.exists():
        m = DATE_MODIFIED.search(page.read_text(encoding="utf-8"))
        if m:
            return m.group(1)
    return claim.get("reviewed") or claim.get("claim_date") or ""


def render_rows(claims: list) -> str:
    return "\n".join(ROW_TPL.format(**c) for c in claims)


def render_itemlist(claims: list) -> str:
    obj = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": "India breach-claim verifications",
        "url": BASE + "#claims",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": i,
                "name": c["title"],
                "url": c["url"],
            }
            for i, c in enumerate(claims, 1)
        ],
    }
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def patch_index(html: str, claims: list) -> str:
    rows = render_rows(claims)
    html, n = re.subn(
        r'(<tbody id="claims-body">\n).*?(\n          </tbody>)',
        lambda m: m.group(1) + rows + m.group(2),
        html,
        count=1,
        flags=re.S,
    )
    if n != 1:
        raise SystemExit("index.html: could not find #claims-body tbody")
    itemlist = render_itemlist(claims)
    html, n = re.subn(
        r'<script type="application/ld\+json">\{"@context":"https://schema\.org","@type":"ItemList".*?\}</script>',
        lambda m: f'<script type="application/ld+json">{itemlist}</script>',
        html,
        count=1,
        flags=re.S,
    )
    if n != 1:
        raise SystemExit("index.html: could not find ItemList JSON-LD block")
    return html


def render_sitemap(repo: Path, claims: list) -> str:
    lastmods = [page_lastmod(repo, c) for c in claims]
    home_lastmod = max([d for d in lastmods if d] or ["2026-12-18"])
    blocks = [
        "  <url>",
        f"    <loc>{BASE}</loc>",
        f"    <lastmod>{home_lastmod}</lastmod>",
        "    <priority>0.9</priority>",
        "  </url>",
    ]
    for c, lm in zip(claims, lastmods):
        blocks += [
            "  <url>",
            f"    <loc>{c['url']}</loc>",
            f"    <lastmod>{lm}</lastmod>",
            "    <priority>0.8</priority>",
            "  </url>",
        ]
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(blocks)
        + "\n</urlset>\n"
    )


def render_llms(txt: str, claims: list) -> str:
    bullets = "\n".join(
        f"- [{c['title']}]({c['url']}): {c['llms_summary']}" for c in claims
    )
    txt, n = re.subn(
        r"(<!-- claims:start -->\n).*?(\n<!-- claims:end -->)",
        lambda m: m.group(1) + bullets + m.group(2),
        txt,
        count=1,
        flags=re.S,
    )
    if n != 1:
        raise SystemExit("llms.txt: claims markers not found")
    return txt


def build(repo: Path = REPO) -> dict:
    doc = load_claims(repo)
    claims = doc["claims"]
    targets = {}

    index_p = repo / "index.html"
    targets[index_p] = patch_index(index_p.read_text(encoding="utf-8"), claims)

    sitemap_p = repo / "sitemap.xml"
    targets[sitemap_p] = render_sitemap(repo, claims)

    llms_p = repo / "llms.txt"
    targets[llms_p] = render_llms(llms_p.read_text(encoding="utf-8"), claims)
    return targets


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="fail if a generated surface is stale; do not write")
    ap.add_argument("--repo", default=str(REPO))
    args = ap.parse_args()
    repo = Path(args.repo)
    targets = build(repo)
    stale = []
    for path, content in targets.items():
        current = path.read_text(encoding="utf-8") if path.exists() else ""
        if current != content:
            stale.append(path)
            if not args.check:
                path.write_text(content, encoding="utf-8")
    if args.check:
        if stale:
            print("Stale derived surfaces (run scripts/build_surfaces.py): " + ", ".join(str(p.relative_to(repo)) for p in stale))
            return 1
        print("Derived surfaces up to date.")
        return 0
    if stale:
        print("Updated: " + ", ".join(str(p.relative_to(repo)) for p in stale))
    else:
        print("Derived surfaces already up to date.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
