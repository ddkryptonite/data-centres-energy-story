# The energy behind AI

An end-to-end data project exploring how data-centre electricity demand grows across regions, facility types and future scenarios. Built by **Daniel Dogbey / Data Engines**.

[Interactive story](https://dataenginesconsult.com/energy-ai) · [Portfolio website](https://dataenginesconsult.com)

The hosted story currently requires its owner's ChatGPT access. Repository visibility and website access are separate.

## What the project does

```text
Manual IEA source check and workbook download
  -> Python extraction, validation and source archiving
  -> Versioned observations in Supabase Energy
  -> Saved SQL analysis views
  -> Server-side website API
  -> Interactive React / Apache ECharts data story

Refresh outcome -> authenticated webhook -> local n8n -> email alerts
```

The website reads the SQL views at runtime. It does not use manually entered chart values or a bundled database snapshot. A reviewed source hash keeps editions separate.

Features include a demand/scenario explorer, regional comparisons, a location map with separate region/country layers, an IT-versus-overhead analysis, and a facility-type chart combining large demand shares with sparse-year sparklines.

## Findings from the 2025 annex

- World data-centre electricity consumption rises from an estimated **416 TWh in 2024** to **946 TWh in the 2030 Base scenario** (+127.4%).
- North America and Asia Pacific contribute **475 TWh** of the **530 TWh** world increase.
- Published PUE improves from **1.41 to 1.29**, while non-IT overhead rises from **121 to 213 TWh**.
- The listed regions do not fully reconcile to the World total. The story explicitly shows the difference.

These cover **all data centres**, not AI-only demand. Scenarios are possible outcomes, not observed results. See [research notes](docs/research-findings.txt).

## Repository structure

| Path | Purpose |
| --- | --- |
| `etl/src/etl.py` | Extract, validate, archive and stage source editions |
| `etl/src/load_supabase.py` | Duplicate-safe upload and field-by-field remote verification |
| `etl/src/refresh.py` | Manually triggered refresh orchestration |
| `etl/src/webhook.py` | Durable notification outbox and authenticated local delivery |
| `etl/src/retry_webhooks.py` | Retry queued notifications without reloading data |
| `etl/automation/` | Docker Compose and sanitised n8n workflow template |
| `etl/refresh_app.pyw` | Desktop workbook picker and refresh window |
| `etl/sql/` | Database setup and ten saved analysis views |
| `etl/tests/` | Validation and upload checks |
| `web/app/` | Story, charts, map and server-side data endpoint |
| `web/public/maps/` | Natural Earth basemap geometry |
| `docs/` | Findings and operating notes |

## Source data

The input is the **IEA Energy and AI 2025 data annex**, supplied as `Data_annex_Energy_and_AI.xlsx`. Start at the [IEA Energy and AI report](https://www.iea.org/reports/energy-and-ai) and check the publisher's available data and terms.

Raw workbooks, database exports, credentials and local runtime files are intentionally excluded from this repository. Supply an authorised workbook locally. The initial workbook normalises to **456 observations**; unlabelled regional-column cells are excluded and logged.

The parser currently targets this annex's layout and the analysis uses a 2024 baseline. A new release with changed years or structure requires review and potentially parser/view changes. Validation stops when the expected layout changes.

## Set up the Python pipeline

Requires Python 3.12+; the optional desktop app also needs tkinter.

```sh
python -m venv etl/.venv
# Windows:
etl/.venv/Scripts/python -m pip install -r requirements.txt
# macOS/Linux: use etl/.venv/bin/python instead.
```

Copy `.env.example` to `.env` and populate your server-side Supabase configuration. Set `SUPABASE_PROJECT_REF` to the same project referenced by the URL. Use a secret/service-role key, never a browser-side key for loading.

For a **new** database, apply these SQL files in order:

1. `etl/sql/create_energy_table.sql`
2. `etl/sql/energy_columns.sql`
3. `etl/sql/analysis_views.sql`
4. `etl/sql/location_mix_views.sql`

These definitions are already applied in the original project. Do not rerun the table-altering migration against that deployment. Views use invoker security; anonymous clients cannot read the tables or views. The website accesses them through its backend.

```sh
python etl/src/refresh.py --source "path/to/Data_annex_Energy_and_AI.xlsx" --edition "IEA Energy and AI 2025 annex" --env-file .env --state etl/state
```

On Windows, after creating `etl/.venv`, double-click `etl/Refresh Energy Data.vbs` for the file-picker interface. No key values appear in the window.

## Refresh and review

1. Check the IEA source for a new release and download its workbook.
2. Validate and load the selected workbook using the refresh app or CLI.
3. Review `etl/state/last_refresh.json`, source issues and `publish_runs.jsonl`.
4. Compare the new edition, check geography reconciliation and review metric definitions.
5. Update the reviewed source hash in `web/app/api/story/route.ts`, then build and deploy the website.

Loading an edition does **not** automatically promote it to the published story. The website's Refresh data button reruns database reads for the selected edition; it does not download a new release.

The input is archived by SHA-256. Repeated loads ignore identical observation keys, existing conflicts stop the load, and successful uploads are checked against every validated observation. A network error can leave the upload outcome uncertain; rerunning safely verifies the existing records. Publish successes/failures are logged locally.

## Webhook monitoring and email alerts

The refresh sends a small outcome event to self-hosted n8n: an event ID, source hash, edition, outcome, record counts and review flags. Failed runs include only the exception class, not the error message or credentials. Events are persisted locally before sending; an unavailable webhook does not change a successful database outcome.

The workflow authenticates requests, validates events, suppresses duplicate alerts for the last 10,000 event IDs, acknowledges receipt, then emails the owner for failures or source review. n8n stores execution history. Google Sheets logging is not connected.

See [automation setup](etl/automation/README.md) for Docker, credentials, importing the template and retries. The original local deployment passed success/failure/authentication/duplicate checks, and a marked email test completed successfully. This public template has no credentials or configured recipient.

## Run the website

Requires Node.js 22.13+.

```sh
cd web
npm ci
npm run dev
```

For local preview, create an ignored `web/.dev.vars` with `SUPABASE_URL` and `SUPABASE_SECRET_KEY`. For hosting, configure these as server-side runtime secrets. The original deployment uses ChatGPT Sites / Cloudflare Workers; its `.openai/hosting.json` retains that Site's identifier. Reusing the project elsewhere requires your own hosting configuration.

Do not use `NEXT_PUBLIC_` prefixes for database secrets. The backend makes fixed read queries to approved views and returns data, not credentials.

## Validation

```sh
python -m unittest discover -s etl/tests -v
cd web
npx tsc --noEmit
npm run build
```

Set `IEA_WORKBOOK` to a local annex path to run the workbook-dependent tests. Without that file, those two tests skip; the two simulated upload tests still run without network access or secrets. The original project passed all four tests with its source present. The reusable loader was also verified live against all 456 existing records, with no duplicate records added. New-record insertion is covered by a simulated HTTP transport rather than an invented live test edition.

GitHub Actions runs the offline checks and website type checks. It does not download source data, access Supabase, refresh the pipeline or deploy the website.

## Interpretation and attribution

- Regional totals and country observations overlap. Do not add the US to North America or China to Asia Pacific.
- Map anchors are approximate positions for aggregate observations, not data-centre facility locations.
- Non-IT electricity overhead includes cooling and other uses; it is not cooling alone.
- The scale/efficiency decomposition is an arithmetic counterfactual, not a causal savings estimate.
- 2035 scenarios are exploratory and excluded from the main 2030 narrative.
- Basemap geometry: [Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/), public domain. The supplied geometry is simplified to country outlines and display names.
- IEA data retains the publisher's terms; this repository does not grant rights to source workbooks. Third-party dependencies retain their respective licences.

## Reproduce the independent Python analysis

After loading the authorised workbook, export the selected edition from Supabase:

```sh
python etl/src/export_analysis.py --env-file .env --source-id YOUR_REVIEWED_SOURCE_SHA256
python etl/src/analyse.py
python etl/src/verify_views.py
```

Exports and computed JSON remain in ignored `etl/analysis/`. The current analysis targets the supplied 2025 annex. REST export verifies numeric results but does not inspect database permissions; permission checks require an administrator's database connection.
