# CTM feature map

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
