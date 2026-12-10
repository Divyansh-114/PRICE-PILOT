# Local and hosted deployment

## Local environment

The root `.env.example` describes backend configuration. Copy it to `.env` to override defaults. The default quick start binds the UI and API to loopback. The Vite proxy routes browser API requests to port 8000. Use the same hostname through an account session. PostgreSQL is supported through `PILOT_DATABASE_URL`; the local fallback is SQLite.

To run a server directly from the isolated environment:

~~~powershell
.\.venv-price-pilot\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
.\.venv-price-pilot\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
~~~

In a second terminal, run `npm.cmd --prefix frontend run dev -- --port 5173 --strictPort`. Docker Compose runs PostgreSQL and applies the same migrations. The backend image includes the model and dataset from `original_ml/`. Check `/api/v1/health` and `/api/v1/models/status` after startup.

## Render and Vercel

1. Create a Render Docker service using the repository's `render.yaml` and an approved PostgreSQL database. Supply the database URL in Render's secret environment configuration. Select an instance with enough memory for the resident forest, SHAP and concurrent requests. [Render Docker services](https://render.com/docs/docker)
2. The backend Docker image includes the compressed original forest and the training CSV. The API verifies their SHA-256 digests before inference. `PILOT_ASSETS_DIR` can point to a deployment-specific copy of these assets.
3. Configure `PILOT_ENVIRONMENT=production`, `PILOT_SECURE_COOKIES=true`, and `PILOT_ORIGINS` as a JSON array containing the exact HTTPS frontend origin. Use frontend and API subdomains under the same registrable domain for reliable browser session cookies. Allow a cross-site cookie only where the host/browser design requires it.
4. Create a Vercel Vite project with `frontend/` as its root. Set `VITE_API_URL` to the API origin at build time. The Vite variable is public and contains the origin only. The supplied SPA rewrite handles routes such as `/app/predict`. [Vite on Vercel](https://vercel.com/docs/frameworks/frontend/vite)
5. Check the health and model status endpoints, register a test account, generate a valuation and test direct navigation to the report.

## Operations

The API logs prediction latency, version and batch count, and records service errors. Poll health and model status from the deployment monitor. Run database migrations once per release before scaling beyond a single instance. API rate limits are per process. Configure trusted proxy IPs and use a shared rate limiter at the ingress if scaling replicas. Store LLM keys and private DB credentials in the backend secret manager. Use the provider guide for optional model configuration.
