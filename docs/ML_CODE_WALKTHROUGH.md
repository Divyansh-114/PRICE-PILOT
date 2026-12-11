# ML code walkthrough

## One price request

1. `frontend/src/valuation.tsx` validates and submits specifications to the same-origin API client in `frontend/src/api.ts`.
2. `api/index.py` routes the Vercel request to FastAPI. `backend/app/schemas.py` declares the validation limits and `backend/app/api.py` calls the active provider.
3. `backend/app/pricing.py` transforms inputs, predicts with the original forest and records request latency. `backend/app/providers.py` independently checks explanation consistency. `backend/app/reports.py` uses that verified result for the PDF.
4. A signed-in request persists its result in the account's history. Guest mode runs the same predictor. PostgreSQL scopes reads using the authenticated user ID.
5. `backend/app/forecast.py` holds features constant except for age and driven distance. Each point uses that same original estimator within its observed domain.

## One research run

1. `notebooks/price_model_experiment.ipynb` installs pinned train dependencies on hosted Colab and checks the snapshot hash.
2. `notebooks/lab/dataset.py` audits missing values and duplicates, filters unusable targets and EVs from the candidate cohort, and fingerprints model inputs.
3. `notebooks/lab/price_experiment.py` separates disjoint groups, fits each pipeline during group-fold search, ranks the models by validation MAE and checks only shortlisted candidates on the final test.
4. `notebooks/lab/diagnostics.py` plots actual outcomes and residuals, grouped learning curve, importance and SHAP. The notebook exports aggregates and the selected pipeline with checksums, which can be verified using `scripts/verify_artifacts.py`.
5. `backend/app/model_evaluation.py` serves version-scoped evidence. `frontend/src/models.tsx` shows study metrics and the release decision.

## One assistant tool request

`backend/app/gemma.py` sends recent conversation text and declared tool schemas. `backend/app/providers.py` maps only declared names to Pydantic schemas and service functions. The backend returns structured tool results and suppresses unverified numeric prose. A model cannot access the user database or call arbitrary URLs. Tool outputs remain untrusted as model instructions, and the UI renders display text rather than interpreting it as markup.

Exercise. Follow the guest sample from browser request to schema and explain which checks would reject invalid kilometers. Then trace a model-generated EMI call that attempts an excessive down payment. [FastAPI request bodies](https://fastapi.tiangolo.com/tutorial/body/) · [Pydantic models](https://docs.pydantic.dev/latest/concepts/models/)
