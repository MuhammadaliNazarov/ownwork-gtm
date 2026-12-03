# Vercel preview

**Status: no working preview.** `vercel deploy` (preview, never `--prod`) uploaded but Vercel marked it **Blocked**:
"the commit author doesn't have permission to create deployments for this project."

- Blocked deployment: https://ctm-4nwuk5ta4-muhammadalinazarov.vercel.app (returns a Vercel login redirect)
- Production `ctm-gtm.vercel.app` was not touched.
- Fix for Ali: set the git author email on this repo to the one on the Vercel account (or add it to the Vercel team), then run `vercel deploy` again from the repo root.
- Local run instead: `python3 -m http.server -d site 8000`, or see `proof/site.png`.
- Routing on deploy: `/` is the site (`outputDirectory: site`), `/api/demo` is the demo form function, every other path falls through to the CTM app, whose start page is `/crm`.
