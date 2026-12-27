# breachverify.cashlessconsumer.in

India breach-claim verification, run by CashlessConsumer's **CyberOpsec** desk.

Every page on this site checks one public breach claim about an Indian entity —
ransomware leak-site cards, tracker entries, screenshots, media reports — against what
the evidence actually shows. Read-only. No PII published. No system probed.

- Site: <https://breachverify.cashlessconsumer.in/>
- Sibling hub (CashlessConsumer's own audits, investigations, disclosures, other claim
  checks): <https://cyber.cashlessconsumer.in/>
- Machine index: `data/claims.json` · Agent entry document: `llms.txt`
- Repo: `CashlessConsumer/breachverify` · GitHub Pages · branch `main`

## What goes here

**Indian entities only** — government departments and DPI (GSTN, NPCI, UIDAI, state
portals…), public-sector banks, financial institutions, companies, universities, ISPs
and telecoms. Anything else, and CashlessConsumer's own audits/investigations, stays on
cyber.cashlessconsumer.in.

## The claimbook ladder (same as cyber)

- **L0 · rumour** — an assertion with nothing archived yet.
- **L1 · captured** — the listing, post or page exists and is archived (leak sites are read over Tor, GET only).
- **L2 · inventory-consistent** — the claimed files, size or sample match the entity and the period claimed.
- **L3 · sample-verified** — a sample is inspected (never published) and is what the claim says it is.
- **L4 · corroborated** — an independent source (entity, regulator, victim, auditor) confirms.
- **L5 · published reporting** — credible newsroom or official report with its own evidence.

Every element is labelled **confirmed**, **inferred** or **not tested**. A leak-site card
is the group's own claim — never proof of a breach.

## Layout

```
breachverify/
├── index.html                          hub — verifications table, method, scope
├── pages/<slug>.html                   one English claim-verification page per claim
├── data/claims.json                    single source of truth for the claim index
├── data/<slug>-watch.json              hourly watcher log (coalesced ranges + updates)
├── templates/verification-page.html    PAGE TEMPLATE — copy, fill {{TOKENS}}
├── templates/watcher.json              watcher log template
├── scripts/build_surfaces.py           regen index table + JSON-LD, sitemap.xml, llms.txt from claims.json
├── scripts/validate.py                 consistency gate run in CI
├── scripts/coalesce_watch.py           collapse no-change probes into "Nothing new found from X to Y"
├── scripts/scaffold.py                 scaffold a claim page + watch log
├── css/style.css · js/main.js          shared theme (forked from cyber; system fonts, no external CDN)
├── images/                             favicon, og.png
├── sitemap.xml · robots.txt · llms.txt · llms-full.txt
├── 404.html · CNAME
└── .github/workflows/deploy.yml
```

## Adding a claim (the short version)

Full runbook and placeholder list: **`Skills/breachverify/SKILL.md`** (workspace).

1. `pages/<slug>.html` from `templates/verification-page.html` (fill every `{{TOKEN}}`).
2. `data/<slug>-watch.json` from `templates/watcher.json` (baseline entry, status `baseline`).
3. One object in `data/claims.json` (including `entity_html`, `claim_html`, `pill_class`,
   `pill_text`, `llms_summary` — order in `claims[]` is newest-first).
4. A short hand-written block in `llms-full.txt`.
5. Run `python3 scripts/build_surfaces.py` (regenerates the `index.html` table + ItemList
   JSON-LD, `sitemap.xml`, and the `llms.txt` list), then `python3 scripts/validate.py`.
6. Commit + push to `main`; GitHub Pages deploys; check the live URL.

## Collapse rule (checks)

The hourly watcher log is a `<details class="watch-details">` block, closed by default.
Its script opens it **only when the watch JSON holds at least one entry whose `status`
is not `no change` and not `baseline`** — i.e. a real finding. No findings → the checks
stay collapsed, with the summary line "no findings · last checked …". Record findings
with `"status": "update"`.

## Deploy & DNS

- GitHub Pages (Actions → `deploy.yml` validates, copies the static tree to `_site`,
  excluding gitignored working state).
- Push deploys skip commits that touch only `data/*-watch.json`; an hourly scheduled run
  (`:17` UTC) publishes watcher logs in one deploy.
- `CNAME` = `breachverify.cashlessconsumer.in`.
- DNS: at the `cashlessconsumer.in` DNS manager, add
  `breachverify CNAME cashlessconsumer.github.io` (same mechanism as `cyber`).

## Analytics

Self-hosted GoatCounter on the CyberOpsec `ocitwo` node — a **separate site/database**
from `cyber.cashlessconsumer.in`:

- Dashboard: <https://ocitwo.hen-economy.ts.net/breachverify/> (sign in as `code@srik.me`; password in Zo `Services/goatcounter/admin.pass`)
- Tracking: `https://stats.cashlessconsumer.in/breachverify/count.js` → `.../breachverify/count` (public Netlify proxy to the Funnel backend)
- Privacy: cookieless, aggregate-only; collects page path, referrer, country and an in-memory session. Individual pageviews, User-Agent, screen size, region and language are disabled; no IP address or User-Agent is stored. Every page footer discloses this.
- The snippet and footer disclosure are in `templates/verification-page.html`, so new pages inherit them.

## Boundaries

Read-only claim review only: no probing the entity, no logins/forms, no downloading
victim data (beyond a single claim sample if the ladder requires it — never published),
no contact with extortion groups, no personal data. Human review before publication.
See `AGENTS.md`.
