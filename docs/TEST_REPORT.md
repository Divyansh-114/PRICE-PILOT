# Verification report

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
- Docker Compose, the hosted GitHub Actions run, and Render/Vercel deployment were not executed. The native Windows PostgreSQL run verified the migration and account workflows.
- The test fixtures exercise optional providers. Real depreciation, damage detection, and calibrated interval outputs require user-supplied models. The assistant also needs a configured language model endpoint and credentials.
