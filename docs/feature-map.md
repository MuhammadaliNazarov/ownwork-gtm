# Feature map

Two things live in this repo. The Ownwork sales site is first; the CTM CRM follows below.

## Ownwork site (`site/`)

| I want to… | Where | What I can verify |
| --- | --- | --- |
| See the pitch | `/` Own your AI workforce | `npm test` checks every link, anchor and image on the page. |
| Understand how it works | How it works | Memory graph, model router, learning loop and the 16 teams. |
| See what's different | Nine features | Earned autonomy, privacy routing, exit button, playbooks, ROI ledger, replay, Monday briefing, org-chart mirror, shadow mode. |
| See what I own | Security and ownership | Exit button, audit log, privacy routing. |
| See prices | Pricing | Indicative setup, managed and fine-tuned models prices, marked as not a quote. |
| Look at the product | Demo | Six image slots in `site/img/`: inbox, departments, graph, router-log, eval, roi. Replace the placeholder PNGs with the same names. |
| Ask for a demo | Book a demo form | Posts to `api/demo.py`. It validates and stores the request. It never emails anyone. |
| See the site as a picture | `proof/site.png`, `proof/site-mobile.png` | Written by `python3 scripts/site_check.py`. |

Pitch material: `pitch/EXPERTS.md` (for consultants), `pitch/targets.csv` (50 public targets), `pitch/outreach.md` (drafts, all unsent), `pitch/PREVIEW.md` (preview link).

Hosting: `/` is the site. The CTM app keeps its own paths and its start page is at `/crm`.

## CTM CRM

| I want to… | Where to go | What I can verify |
| --- | --- | --- |
| Start fresh | Overview | CTM opens with zero records, payments, tasks, and runs. |
| Keep projects separate | Projects and the project selector | Each new project gets its own stages. Selecting a project scopes its records, tasks, runs, receipts, and reporting. A direct link to another project’s record shows it as unavailable. |
| Track a lead and where it came from | Records → New record | Add contact details, lead source, value, and notes. Search the record list or workspace by source. |
| Customize my pipeline | Pipeline → Manage stages | Rename or reorder stages within the selected project. Choose an Open, Won, or Closed outcome. |
| Convert a lead | Pipeline → Move | A Won outcome converts a lead to a Customer and includes the deal in won value. |
| Keep track of the next contact | Follow-ups and the record detail | Create a dated follow-up, complete or reopen it, and add an activity note. |
| See what my automations did | Automations | A matching stage entry creates a task or records a disabled-rule skip. Retrying a command preserves a single run. |
| Record money received | Money received or a customer’s detail | Each receipt has a project, customer, positive USD amount, date received, and optional note. |
| Correct a receipt | Payments ledger → Void | The original entry stays visible as Voided. Its activity is linked to the customer and its amount drops out of receipt totals. |
| Understand revenue and workload | Overview and Reports | See monthly and all-time receipts alongside pipeline and won values. Reports also list sources, overdue tasks, and open records without a follow-up. |
| Work in two windows | Edit record | A stale save is rejected. Close and reopen the editor to see the latest record. |
| Present CTM to my team | [ctm-gtm.vercel.app](https://ctm-gtm.vercel.app) | Opens without sign-in on invented sample data, marked **Demo workspace** in the sidebar. Not for real customers or money. |

## Verification

- [Regression results](proof/store-tests.txt) cover project ownership, stale writes, Won conversion, migration, automations, receipt totals, voids, and runtime imports.
- [Browser results](proof/browser/browser-checks.txt) cover the lead-to-receipt workflow, two tabs, switching projects, mobile navigation, and reloads.
- [Hosted checks](proof/cloud/) cover the sample data, refused cross-site writes, simultaneous edits, retried payments and automations, the full browser workflow on the preview, and the live production demo.
- [Synthetic summary](proof/synthetic-summary.json) shows the amounts calculated from invented records and receipts. The default CTM project is empty.
