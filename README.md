# Federal Docket Dashboard

A daily GitHub job searches CourtListener's RECAP archive for your keywords and saves matches to `docs/data.json`. The dashboard (`docs/index.html`) reads that file and shows summary cards, charts, filters, a filings view and a cases view.

No Google Cloud, no email, no server.

## Setup (about 15 minutes)

1. **CourtListener token.** Create a free account at courtlistener.com and copy your API token from your profile's API / developer tools page.
2. **GitHub repo.** Create a new repo and upload everything in this folder. Keep the `.github/workflows` and `docs` folder paths.
3. **Add the token as a secret.** In the repo: Settings → Secrets and variables → Actions → New repository secret. Name it `CL_TOKEN` and paste the token.
4. **Fill the dashboard for the first time.** Go to the Actions tab, choose "Refresh docket data", click "Run workflow", and enter `60` for lookback days. Later runs happen daily on their own and use 7.
5. **Turn on GitHub Pages.** Settings → Pages → Source: "Deploy from a branch" → Branch: `main`, folder: `/docs`. Your dashboard appears at `https://<your-username>.github.io/<repo-name>/`.

## Privacy: read before step 5

On a free GitHub account, Pages requires a **public** repo, which makes the dashboard, `data.json` and your keyword list public. Court filings are public records, but your keyword list shows what you are tracking. The token stays secret either way. Options:

- Accept a public repo and choose neutral-looking keyword labels in `queries.json` (the search text itself is visible too).
- Use a paid GitHub plan that allows Pages on private repos and restricted access.
- Skip Pages. Download `docs/data.json` from the repo, open `docs/index.html` on your computer, and use "Load file" to view it.

## Using the dashboard

- Click a keyword bar to filter by it. Use the search box, court, status and date filters to narrow results.
- **Filings** shows each matching document. **Cases** groups filings by docket.
- The **Status** dropdown (New / Reviewed / Follow up / Ignore) is saved in your own browser only. It does not sync between devices or people.
- **Export CSV** downloads whatever is currently filtered.

## Testing first (optional)

Open `docs/index.html` and load `sample-data.json` with "Load file" to see the layout. Those entries are fake and labeled as samples. To test the real search from your computer:

```
pip install -r requirements.txt
export CL_TOKEN=your-token
python monitor.py --dry-run
```

## Limits

- Only filings in CourtListener's RECAP archive appear. Many PACER filings are not there.
- The search date parameter (`entry_date_filed_after`) came from third-party documentation. If the first run errors or returns nothing for every query, send me the error.
- "Tenure" is a noisy term. Tighten the queries in `queries.json` after a week of results.
- Each run looks back 7 days and skips known documents, so late-arriving filings are still caught.
