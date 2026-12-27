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
4. Register: row in `index.html` `#claims` table · object in `data/claims.json` ·
   `<url>` in `sitemap.xml` · line in `llms.txt` + block in `llms-full.txt`.
5. Commit: `git -c user.name="srikanthlogic" -c user.email="code@srik.me" commit -m "<entity>: <claim> verification page"`; push `main`; confirm the live URL returns 200.

## Non-negotiables

- **Collapse rule:** the watcher log `<details class="watch-details">` stays closed
  unless the watch JSON has an entry whose `status` is not `no change` and not
  `baseline` (use `"status": "update"` for findings). Keep the template script as is.
- **Coalesce empty probes (binding):** never leave one row per empty probe. Consecutive
  `no change` entries must collapse into a single range row whose note starts
  **"Nothing new found from X to Y"** (`from_utc`/`from_ist`, `utc`/`ist` = range end,
  `range_utc`/`range_ist`, `checks`, `status: "no change"`). Watchers prepend their
  run entry and then run
  `python3 /home/workspace/Skills/breachverify/scripts/coalesce_watch.py data/<slug>-watch.json`
  before committing. `update`/`baseline` entries are never merged.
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
- **Daily India Breach Claim Verification** (automation `4b9d621b-8491-4db8-baa4-d750f5820d47`, 08:30 IST, TokenRouter DS4.1 Flash): scans for new India-entity breach claims, scaffolds a baseline page from the template, registers it, pushes, and Telegrams only when it adds a page. State: `data/intake-state.json`.

## Structure

```
index.html · pages/ · data/ · templates/ · css/ · js/ · images/
sitemap.xml · robots.txt · llms.txt · llms-full.txt · 404.html · CNAME
.github/workflows/deploy.yml   (copies pages css js data images 404.html index.html CNAME robots.txt sitemap.xml llms.txt llms-full.txt to _site)
```
