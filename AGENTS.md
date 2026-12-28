# BreachVerify repo — agent instructions

Site: https://breachverify.cashlessconsumer.in/ · Repo: `CashlessConsumer/breachverify`
Owner: **CyberOpsec** desk (CashlessConsumer). Sibling hub: https://cyber.cashlessconsumer.in/

## What this repo is

India-entity breach-claim verification pages. One claim per page under `pages/`,
watcher log per claim under `data/<slug>-watch.json`, claims index in
`data/claims.json` + the `#claims` table in `index.html`.

**Scope: Indian entities only** (government/DPI, PSU banks, financial institutions,
companies, universities, ISPs/telcos). CashlessConsumer's own audits/investigations and
non-India or desk-history items stay on cyber.cashlessconsumer.in.

## Workflow — read first

1. Read `/home/workspace/Skills/breachverify/SKILL.md` (runbook + all `{{TOKENS}}`).
2. Copy `templates/verification-page.html` → `pages/<slug>.html`; fill every token;
   no `{{TOKEN}}` may remain.
3. Copy `templates/watcher.json` → `data/<slug>-watch.json`; add baseline entry
   (`"status": "baseline"`); `page` = canonical URL.
4. Register in `data/claims.json` (the single source of truth): append the claim object
   with the display fields `entity_html`, `claim_html`, `pill_class` (`info`/`warn`),
   `pill_text`, `llms_summary`. The index row also uses `claim_date`; order of
   `claims[]` is newest-first and drives table, sitemap and `llms.txt` order.
   Add the hand-written block for the claim in `llms-full.txt` (the only surface not
   generated).
5. Generate + validate:
   `python3 scripts/build_surfaces.py` (rebuilds the `index.html` `#claims` table +
   ItemList JSON-LD, `sitemap.xml`, and the `llms.txt` list between its
   `<!-- claims:start -->` / `<!-- claims:end -->` markers) then
   `python3 scripts/validate.py` (must print OK). Commit
   `git -c user.name="srikanthlogic" -c user.email="code@srik.me" commit -m "<entity>: <claim> verification page"`; push `main`; confirm the live URL returns 200.

## Non-negotiables

- **Collapse rule:** the watcher log `<details class="watch-details">` stays closed
  unless the watch JSON has an entry whose `status` is not `no change` and not
  `baseline` (use `"status": "update"` for findings). Keep the template script as is.
- **Coalesce empty probes (binding):** never leave one row per empty probe. Consecutive
  `no change` entries must collapse into a single range row whose note starts
  **"Nothing new found from X to Y"** (`from_utc`/`from_ist`, `utc`/`ist` = range end,
  `range_utc`/`range_ist`, `checks`, `status: "no change"`). Watchers prepend their
  run entry and then run `python3 scripts/coalesce_watch.py data/<slug>-watch.json`
  (same file as `Skills/breachverify/scripts/coalesce_watch.py`, symlinked) before
  committing. `update`/`baseline` entries are never merged.
- **Derived surfaces are generated:** never hand-edit the `#claims` table, ItemList
  JSON-LD, `sitemap.xml` or the `llms.txt` claims list — edit `data/claims.json` and run
  `scripts/build_surfaces.py`. `scripts/validate.py` + `build_surfaces.py --check` run in
  CI and fail the deploy on drift. Sitemap `lastmod` comes from each page's
  `dateModified`.
- **No working state in git or the site:** `data/feed-sweep-state.json` and
  `data/intake-state.json` are gitignored and local-only (never committed; excluded from
  `_site` in the deploy). Never `git add -f` them.
- **No third-party fonts/CDNs:** pages must not load Google Fonts or other external
  assets; the CSS uses system font stacks. `validate.py` fails if a Google Fonts link
  returns.
- Passive claim review only: GET/HEAD on public sources; leak sites over Tor GET only;
  never probe the entity, never log in, never submit forms, never contact the group,
  never download victim data (a single claim sample only if needed — never published),
  never publish PII.
- Every claim carries a claimbook level (L0–L5) and confirmed / inferred / not tested
  labels; cite file paths, URLs, timestamps and hashes.
- Severity/claims can be corrected; cite the new evidence and `dateModified`.
- Human review before anything is announced publicly; alerts only on real findings.
- **Analytics:** self-hosted GoatCounter at `https://ocitwo.hen-economy.ts.net/breachverify/` (separate from cyber). New pages inherit the snippet and footer analytics disclosure from `templates/verification-page.html` — keep both.

## Automations (Zo)

- **GSTN × MeduzaLocker hourly watcher** (automation `57a8dfed-27f1-437b-8634-574566fc3bbd`): updates `data/gstn-medusalocker-watch.json` hourly, commits/pushes; Telegram only on a real finding.
- **Daily India Breach Claim Verification** (automation `4b9d621b-8491-4db8-baa4-d750f5820d47`, 08:30 IST, TokenRouter DS4.1 Flash): scans for new India-entity breach claims, scaffolds a baseline page from the template, registers it in `claims.json`, runs `build_surfaces.py` + `validate.py`, pushes, and Telegrams only when it adds a page. State: `data/intake-state.json` (local-only, gitignored).
- **TheThreatWire × India breach watch** (automation `ecdcf231-d130-40f6-ab37-d1216620ac71`, every 6h at :12, TokenRouter DS4.1 Flash): reads @TheThreatWire's X timeline (`bird user-tweets @TheThreatWire -n 60 --json`), filters India-entity breach claims, dedupes, verifies new ones into baseline pages (max 2/run; ambiguous → candidates). State: `data/x-threatwire-state.json` (local-only, gitignored, not deployed); run log: `CyberOpsec/notes/breachverify-threatwire-log.md`; Telegram only on a new page.
- **Hourly watchers** (Coal India `02f2323e-…`, CloudSEK `e52079c4-…`, ICMR `0f5b139f-…`, BESCOM `94d25d3f-…`): each appends its log, runs `coalesce_watch.py`, commits and pushes. Watch-only pushes skip the push deploy trigger; the hourly scheduled workflow (`17 * * * *` UTC) publishes them in one deploy. A page-affecting change (update/HTML) pushes and deploys immediately.

## Structure

```
index.html · pages/ · data/ · templates/ · css/ · js/ · images/
scripts/build_surfaces.py   regenerate index table + JSON-LD, sitemap.xml, llms.txt from data/claims.json
scripts/validate.py         repo consistency gate (run in CI before deploy)
scripts/coalesce_watch.py   collapse consecutive no-change watch entries into ranges
scripts/scaffold.py         scaffold a new claim page + watch log
data/feed-sweep-state.json · data/intake-state.json · data/x-threatwire-state.json   gitignored working state (not deployed)
sitemap.xml · robots.txt · llms.txt · llms-full.txt · 404.html · CNAME
.github/workflows/deploy.yml   validate → copy to _site (minus working state); push deploys unless
                               only data/*-watch.json changed; hourly schedule at :17 UTC deploys watch logs
```
