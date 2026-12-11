# PRICE-PILOT 2.0

Intelligent Car Valuation, Market Analytics & AI-Powered Buying Assistance

PRICE-PILOT estimates used-car prices in INR with the original Random Forest and its reconstructed notebook preprocessing. The workspace includes valuation reports, SHAP, deal analysis, comparisons, recommendations, market analytics and ownership tools.

## Live demo

[Open PRICE-PILOT](https://price-pilot-2.vercel.app/) or [run a sample valuation](https://price-pilot-2.vercel.app/app/predict). The React app and FastAPI backend share the Vercel Hobby deployment. [API documentation](https://price-pilot-2.vercel.app/docs) · [Health](https://price-pilot-2.vercel.app/api/v1/health) · [Provider status](https://price-pilot-2.vercel.app/api/v1/models/status)

Guest valuation, explanations and PDF reports are available on the live demo. Registered users can save vehicles and review their prediction and comparison histories using Supabase Free PostgreSQL. See [deployment](docs/DEPLOYMENT.md) for the migration and environment setup.

## Start on Windows

From PowerShell in `D:\CAR_MODEL`, use the environment prepared for this project.

~~~powershell
.\scripts\Start-PricePilot.ps1
~~~

Open [PRICE-PILOT locally](http://127.0.0.1:5173) or the [dashboard](http://127.0.0.1:5173/app). FastAPI provides [Swagger UI](http://127.0.0.1:8000/docs) and [OpenAPI JSON](http://127.0.0.1:8000/openapi.json). Press Ctrl+C in the terminal to stop both local services.

On a fresh checkout, install Python 3.11 and Node.js 22 or newer, then run `.\scripts\Start-PricePilot.ps1 -Install`. The clone includes the compressed trained model and its training CSV under `original_ml/`. The backend loads them automatically. Python dependencies go into `.venv-price-pilot`, and Node dependencies go into `frontend/node_modules`.

Local startup defaults to SQLite in `runtime/`. Set a PostgreSQL connection string in the root `.env` to run the app against PostgreSQL. Docker Compose includes PostgreSQL and exposes the app at [port 8080](http://127.0.0.1:8080).

~~~powershell
docker compose up --build
~~~

## Run the checks

~~~powershell
.\.venv-price-pilot\Scripts\python.exe -m pytest backend/tests -q
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend run test:e2e
~~~

Run Playwright with ports 5174 and 8014 free so it can create isolated test servers. It uses Microsoft Edge on Windows when available. On other systems, install Chromium with `npx playwright install chromium` from `frontend/`.

For production browser tests, set `PILOT_E2E_URL` to the deployed origin. Set `PILOT_E2E_GUEST_ONLY=true` for a deployment with account storage disabled. The GitHub Actions workflow also supports running this suite against production manually.

## Project documentation

- [Architecture and API](docs/ARCHITECTURE.md)
- [Model integration guide](docs/ML_INTEGRATION_GUIDE.md)
- [Model preservation and prediction parity](docs/MODEL_PRESERVATION.md)
- [Training assets and dataset attribution](original_ml/README.md)
- [Module availability](docs/MODULE_STATUS.md)
- [Local and hosted deployment](docs/DEPLOYMENT.md)
- [Verification report](docs/TEST_REPORT.md)
- [Machine learning experiments and Colab instructions](reports/PRICE_PILOT_COMPLETE_ML_REPORT.md)
- [Model Intelligence dashboard](https://price-pilot-2.vercel.app/app/models)

## Model availability

The public app supports guest valuations with the original Random Forest and Tree SHAP. Sign in to save vehicles, revisit predictions and use the Gemma 4 buying assistant. The age-and-mileage scenario reruns the original model on adjusted vehicle inputs. Forecasting changes in the future market requires dated sales data.

Damage detection awaits a licensed, evaluated detector. Calibrated intervals and verified accuracy metrics await independent completed-sale data. The model integration guide links to both Colab workflows and specifies the required inputs. [Live app](https://price-pilot-2.vercel.app/app) · [Provider status](https://price-pilot-2.vercel.app/api/v1/models/status) · [Model integration guide](docs/ML_INTEGRATION_GUIDE.md)

## Production model and research

The active estimator is the original Random Forest `rf-974b04dbcc49`. It models archived CarDekho advertised prices in INR. Recent market trends and completed-sale prices require separately sourced dated data. The platform offers hypothetical age-and-mileage scenarios, historical market charts, rule-based recommendations, and a hosted Gemma assistant that calls validated application tools.

A hosted Colab study compared ten regressors. The validation-selected research forest scored R² 0.910 and MAE ₹1,05,559 on 2,284 held-out listings. These internal results apply only to the candidate artifact. The candidate and its intervals remain research because of coverage gaps and the lack of independent validation. Vehicle damage detection is a [future extension](FUTURE_DAMAGE_DETECTION_INTEGRATION.md).

[Model Intelligence and charts](https://price-pilot-2.vercel.app/app/models) · [Technical PDF](reports/PRICE_PILOT_COMPLETE_ML_REPORT.pdf) · [Curated metrics](reports/MODEL_METRICS.csv) · [Dataset quality and licensing](reports/DATASET_ANALYSIS_REPORT.md) · [Restore the project](RESTORE_PROJECT.md) · [Learning guide](docs/AI_ML_LEARNING_GUIDE.md) · [Release verification](FINAL_RELEASE_REPORT.md)
