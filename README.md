# CTM workspace

CTM is a local CRM for tracking leads, customers, follow-ups, automation runs, and USD payments. A fresh workspace opens on one empty project named CTM, with five editable pipeline stages.

## Run locally

From the project directory, run `python3 server.py` and open the local workspace. The application uses Python 3.10 or later, SQLite from the Python standard library, and browser JavaScript. It binds to loopback and serves the interface, icons, and scripts locally. [Open CTM](http://127.0.0.1:4327)

The working database lives in `.local/workspace.sqlite3`. Restarting preserves it. On first startup, an older shared-stage database is upgraded in a transaction. Its projects inherit their existing stages, and records, rules, tasks, and automation history keep their links. To start fresh on another computer, copy the source and assets and leave the machine-specific `.local/` directory behind.

## Hosted demo on Vercel

[ctm-gtm.vercel.app](https://ctm-gtm.vercel.app) is a public demo for presenting CTM. Anyone with the link can open and edit it, with no sign-in. It runs on the Hobby plan and is not for real customers or real money. On first use it fills itself with invented sample data from `demo/sample.py`: two projects, eight people, follow-ups, automation runs and receipts. The sidebar says **Demo workspace · Invented sample data**.

- **Runtime:** `api/index.py` runs `cloud/handler.py`, which reuses the local handler from `server.py`. `vercel.json` routes every path through it, so only the interface and API are served, never source or local files. A POST from another website is refused.
- **Storage:** Postgres on Neon's free plan. Production and preview have separate databases. Each command runs in one transaction under a single workspace lock, as in SQLite, so stale-edit checks and repeated requests behave the same.
- **Settings:** Vercel holds `DATABASE_URL` (set by the Neon integration) and `CTM_TIMEZONE=America/Los_Angeles`, which sets follow-up due dates and the latest allowed payment date. Without `DATABASE_URL`, every request is refused.
- **Access:** preview deployments also require Vercel login. Production is public.
- **Uploads:** `.vercelignore` is an allowlist. Only `api/`, `cloud/`, `crm/`, `demo/`, `web/`, `public/`, `server.py`, `requirements.txt` and `vercel.json` are uploaded. `.local/`, docs, tests, scripts and `.env` files stay on this computer.
- **Deploy:** run `vercel deploy` for a preview, or `vercel deploy --prod` for production.
- **Reset to the original sample data:** in the Neon database, run `DROP TABLE runs,payments,tasks,activity,records,rules,stages,projects,commands CASCADE`, then redeploy. The first visit recreates the tables and sample data.
- **Check a preview:** set `CTM_TEST_URL` and `CTM_BYPASS` (the Vercel automation bypass secret in `.local/bypass.txt`), then run `python3 scripts/cloud_check.py`. For the browser flow, also set `CTM_TIMEOUT_MS=15000`. Both expect a freshly reset preview database. Never run them against production.

## Track a lead through payment

1. Open **Records → New record**. Choose the project, enter the lead’s name, source, and deal value, and save. Search by name, company, or lead source.
2. Under **Automations → New rule**, choose a project and stage, then set a follow-up title and due offset. In **Pipeline**, move the lead into that stage. **Follow-ups** shows the task and **Automations** shows the run outcome. A disabled matching rule logs a skipped run.
3. Move the lead into a stage whose outcome is **Won**. The record becomes a Customer. Stage names, order, and outcomes are configurable under **Pipeline → Manage stages** for each project.
4. Choose **Money received → Record payment**, or record a payment from the customer’s detail page. Enter a positive USD amount, the date received, and an optional note. Partial payments and multiple payments per customer are supported.
5. For a correction, open the ledger, choose **Void**, and confirm. The original amount and note stay visible. Activity records the correction, and the receipt totals update.
6. Open **Reports** to see monthly and all-time receipts, open pipeline value, won value, source counts, overdue follow-ups, and open records that need a next step. Use the project selector to change scope.

## How the totals work

| Measure | Calculation |
| --- | --- |
| Open pipeline | Deal value of active records in stages with an Open outcome |
| Won value | Deal value of active records currently in stages with a Won outcome |
| Received this month | Unvoided payment amounts dated in the current local calendar month |
| Received all time | All unvoided payment amounts in the selected scope |

A stage move changes deal reporting. Recording a payment changes receipts. Archiving a customer preserves their payment history.

## Checks and proof

Run `npm test` with Node 20+ and Python installed. The suite uses their built-in test runners. To include the Postgres tests, install `requirements.txt` and set `CTM_TEST_POSTGRES` to a server URL that can create databases. Each test creates and drops its own database. Run `python3 scripts/proof.py` to create an independent synthetic database and refresh the numeric proof. Open it with `python3 server.py --proof --port 4318` and select **All projects** to see the invented examples.

The optional browser check uses Playwright and Chromium. With an existing installation, run `CTM_PLAYWRIGHT=/absolute/path/to/playwright python3 scripts/browser_check.py`. To install locally for testing, run `npm install --no-save --no-package-lock playwright`, `npx playwright install chromium`, then `python3 scripts/browser_check.py`. The runner creates a disposable workspace and writes screenshots and verification results under `docs/proof/browser/`.

- [Feature map](docs/feature-map.md)
- [Python and JavaScript test output](docs/proof/store-tests.txt)
- [Synthetic totals and automation outcomes](docs/proof/synthetic-summary.json)
- Hosted proof: [Playwright on the preview](docs/proof/cloud/browser-checks.txt), [API and concurrency checks](docs/proof/cloud/api-checks.txt), [production checks](docs/proof/cloud/production-checks.txt), [demo overview](docs/proof/cloud/prod-01-demo-overview.png), [uploaded files](docs/proof/cloud/uploaded-files.txt)
- [Playwright checks](docs/proof/browser/browser-checks.txt), [overview screenshot](docs/proof/browser/02-crm-overview.png), and [ledger screenshot](docs/proof/browser/04-money-received.png)

## Source layout

| Path | Responsibility |
| --- | --- |
| `crm/schema.sql`, `crm/database.py` | SQLite schema, initialization, legacy migration, project-owned foreign keys |
| `crm/store.py` | Validated commands, transactions, optimistic concurrency, automation and payment activity |
| `crm/postgres.py`, `crm/schema_postgres.sql` | Postgres connection and schema for the hosted workspace (the only third-party import) |
| `server.py` | Local HTTP entry point, static assets and JSON API |
| `cloud/`, `api/index.py`, `vercel.json` | Hosted demo handler and the Vercel entry point |
| `demo/sample.py` | Invented sample workspace, shared by the hosted demo and `scripts/proof.py` |
| `web/` | Browser navigation, forms, project views, styling and reports |
| `scripts/`, `tests/` | Isolated synthetic proof and regression tests |
