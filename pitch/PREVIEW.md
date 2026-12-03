# Preview

**Local only.** Vercel is not used for now.

```bash
python3 scripts/serve_site.py
```

Opens http://127.0.0.1:8000. The demo form works: requests are saved to `.local/demo-requests.jsonl` and nothing is emailed.

Picture of the site: `proof/site.png` (desktop), `proof/site-mobile.png`.

Later, on Vercel: `/` is the site (`outputDirectory: site`), `/api/demo` is the form function, other paths fall through to the CTM app (start page `/crm`). A first preview deploy was blocked because the git author is not allowed on the Vercel project.

Before going live: demo requests on Vercel are kept only on temporary disk and in the function log (one hour on the Hobby plan). Add durable storage (the CTM Postgres, for example) before pointing real traffic at the form.
