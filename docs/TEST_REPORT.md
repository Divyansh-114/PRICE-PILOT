# Verification report

[The final release report](../FINAL_RELEASE_REPORT.md) contains the most recent production, CI and restoration checks. The earlier verification records follow below.

## Original forest evaluation provenance

The archived notebook saves its forest in a separate fit from the one that produced the displayed test scores. Its categorical encoders and scaler were fitted before the random split. Reconstructing the documented split on the preserved CSV gives 12,328 training rows and 3,083 test rows. Of those test rows, 420 have the same ten application input fields as at least one training row. Those matches cannot establish vehicle identity because the archive has no stable vehicle IDs. The historical notebook also used the original CSV row index, whereas the live predictor sets that input to zero for a user-entered car.

The archive has no dated, independent evaluation suitable for reporting deployed-model R², MAE or RMSE. The CarDekho listing repackages reviewed during this release do not establish separation from the training material or verified completed-sale prices. The 7,253-row Used Cars Price Prediction candidate does not document final-sale provenance and the required seller and sale-date fields were unavailable for validation. The public UI keeps metrics and calibrated intervals unavailable. The Colab workflow computes both on new authorized sales, using the exact deployed preprocessing and recording input and model hashes. [CarDekho data source](https://www.kaggle.com/datasets/nehalbirla/vehicle-dataset-from-cardekho) · [Used Cars Price Prediction candidate](https://www.kaggle.com/datasets/nitishjolly/used-car-price-prediction) · [Colab calibration and evaluation](https://colab.research.google.com/github/Divyansh-114/PRICE-PILOT/blob/main/notebooks/price_interval_calibration.ipynb)

## Vercel Hobby deployment

The public Vercel function runs the original `rf-974b04dbcc49` artifact. A production request for the four-year-old sample Creta returned ₹9,30,180. The Tree SHAP baseline and contributions reconstructed that estimate within ₹0.01. The public vehicle catalogue preserved both query parameters, and the FastAPI OpenAPI document was reachable.

| Measurement | Observed |
| --- | --- |
| Vercel CLI function package size | 82.83 MB |
| Local installed dependency files, excluding Python bytecode caches | 393.8 MiB across 50 distributions |
| Compressed forest and training CSV | 19.29 MiB and 1.30 MiB |
| Local Python RSS after forest and preprocessing load | 260.3 MiB |
| Local peak RSS after first verified SHAP request | 415.9 MiB |
| Local forest and preprocessing load | 1.96 s |
| Local single-request inference, including preprocessing | 48.7 ms median, 76.5 ms p95 across 30 warm calls |
| Production health first request following promotion | 3.25 s end to end |
| Production end-to-end warm prediction | 405–835 ms across six requests |
| Production first SHAP HTTP response | 1.31 s |

Local measurements used the existing Windows Python 3.11.15 environment, scikit-learn 1.9.0 and SHAP 0.51.0 with one BLAS and OpenMP thread. The Vercel runtime uses Python 3.12. Windows process RSS is distinct from Vercel's runtime memory accounting. The timings describe this test session. The archived model has no verified held-out evaluation record, so the UI marks R², MAE and RMSE as unavailable.

The production guest browser run passed 7 scenarios. It covered navigation, desktop, tablet and mobile layouts, the real sample prediction, reconciled SHAP, a downloaded PDF with a valid file signature, comparison and recommendation results, market charts, deal analysis, calculators, invalid input, and retry after a simulated outage. The account scenario was skipped on the guest deployment. The GitHub Actions jobs for CI and public smoke tests also passed. [Workflow run](https://github.com/Divyansh-114/PRICE-PILOT/actions/runs/48630626874)

The local browser run passed all 8 scenarios, including registration, login, and persistence of saved vehicles, predictions and comparisons across sessions. The PostgreSQL backend suite passed 9 tests after applying revision `0002`; a database check confirmed row-level security on all 13 migration and application tables and no table access for the three Supabase API roles. The frontend passed 3 unit tests and the TypeScript/Vite build. Route splitting reduced the initial JavaScript entry from 203.46 kB to 174.85 kB gzip in the local builds.

## Original local verification

Local checks ran on Windows on 10 December 2026. The backend used CPython 3.11.15 in `.venv-price-pilot` with scikit-learn 1.9.0.

| Check | Result |
| --- | --- |
| Backend test suite with SQLite | 9 passed |
| Backend test suite with PostgreSQL 17.12 | 9 passed after migrating to Alembic revision `0001` |
| Frontend unit suite | 3 passed |
| Microsoft Edge Playwright suite | 6 passed, including a mobile viewport and navigation across the primary routes |
| TypeScript and Vite production build | Passed |
| Original file verification | Original model, notebook and CSV match the backup SHA-256 values |
| Original-model regression | Three cases matched direct forest inference, with matching transformed feature vectors |
| Valuation PDF | Download passed in the browser. A one-page A4 report was rendered and inspected for the INR amount, assessment, explanation chart and pagination. |
| Frontend dependency audit | 0 reported vulnerabilities after upgrading the affected libraries |

The API checks cover account registration, login, logout, cross-origin protection, user isolation, saving and removing valuations, comparisons, recommendation filters, market provenance, EMI and ownership calculations, input errors, and forecast, upload, uncertainty and chat adapter fixtures. The Edge tests complete a real signed-in valuation, check SHAP, save the vehicle and download its PDF. The screenshots cover the public landing, dashboard and a mobile provider page.

## Warnings and coverage limits

- The production build emits a chunk-size warning and removes malformed purity annotations from the Zod dependency. The market chart is loaded separately.
- Starlette warns about the older TestClient transport and pandas warns when the regression reference executes the notebook's original dtype selection.
- This original run used native Windows PostgreSQL for the migration and account workflows.
- The test fixtures exercise optional providers. Real depreciation, damage detection, and calibrated interval outputs require user-supplied models. The assistant also needs a configured language model endpoint and credentials.
