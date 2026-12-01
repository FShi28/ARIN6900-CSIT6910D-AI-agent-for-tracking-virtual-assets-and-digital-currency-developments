# Virtual Asset Intelligence

The app opens Daily Briefing and covers virtual-asset regulation, financial news,
research and analyst chat across jurisdictions. All views and chat retrieval exclude
cryptocurrency subjects and unrelated headlines; stablecoins, CBDCs and tokenised
real assets remain in scope.
Market sources cover stablecoins and RWA; cryptocurrency market feeds are excluded.
Research Library is ordered by publication date, newest first, with undated items last.
AI document assessments and analyst chat follow the original remote-main workflow.

## Daily update sources

The application prioritises daily discovery, not the size of the historical library.

| Live entry point | Daily purpose |
|---|---|
| HKMA stablecoin topic page and regulatory repository | New or revised official stablecoin documents |
| HKMA press-release RSS | Recent announcements |
| SFC circular search and news search | Newly published circulars and announcements |
| HKSAR Government RSS | Recent government policy announcements |
| FSTB press archive | Current-year policy announcements, including items no longer in RSS |
| FSTB consultation/policy index | New consultation papers and conclusions |
| Charltons, ASIFMA and Linklaters | Stablecoin-related legal and industry publications |

The default worker checks these sources every 24 hours while the app/server stays
running. It does not download the fixed historical catalogues on every run. A small
rotating budget (three documents per channel) rechecks previously collected files;
new documents take priority. Content hashes avoid duplicate versions. Daily SFC and
FSTB scans cover the current year, plus the previous year in January/February.

The monitor refreshes every minute and displays each channel's last attempt and
last successful check. Failed or incomplete checks and checks older than 30 hours
are flagged. A successful check with no new articles is distinct from a failed fetch.
Previous evidence remains available after failures; failed or partial runs retry after
one hour (or sooner when the configured interval is shorter). The **Check sources now** button
requests an immediate background run.

Fixed policy PDF links are background evidence, not live discovery feeds. Full
historical backfill is a separate manual command. Page/batch limits and the selected
sources bound coverage; a recent successful check is not a claim of legal completeness.
The server and computer must remain running for unattended daily collection; this
repository does not install an OS scheduler or a hosted service.

Install with `python -m pip install -r requirements.txt`, then run:

```powershell
python -m streamlit run src/app.py --server.address 127.0.0.1 --server.port 8503
```

Run a daily check now: `python src/hk_discovery.py --daily`.

Optional historical backfill: `python scripts/collect_hk_stablecoins.py`.
Discovery-only refresh: `python src/hk_discovery.py`.

Coverage is bounded: RSS feeds provide recent announcements, not complete historical
archives. Curated publications supplement them. Failed sources retain prior snapshots;
check the collection status before treating the corpus as current or complete.

## Evidence and local files

Raw response bytes and SHA-256 hashes are preserved under `data/raw/`.
HKMA evidence uses `data/ingestion/hkma.sqlite`; collected official publications
also use `data/ingestion/research/`. SFC news JSON is preserved unchanged and its
HTML body is extracted into searchable evidence chunks.

Discovery configuration: `config/hk_discovery.json`.
Reviewed historical policy publications: `config/hk_policy_sources.json`.
Broad digital/virtual-asset headlines are checked for stablecoin relevance in the body.
Discovery report and queue: `data/ingestion/hk_stablecoins/`.
Market configuration: `config/market_sources.json` (stablecoins and RWA).
Runtime databases, raw files and logs remain local and are not source artifacts.

Run the regression suite with `python -m pytest tests -q`.
