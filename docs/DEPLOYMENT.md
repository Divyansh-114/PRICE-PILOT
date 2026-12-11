# Local and hosted deployment

## Local environment

The root `.env.example` describes backend configuration. Copy it to `.env` to override defaults. The default quick start binds the UI and API to loopback. The Vite proxy routes browser API requests to port 8000. Use the same hostname through an account session. PostgreSQL is supported through `PILOT_DATABASE_URL`; the local fallback is SQLite.

To run a server directly from the isolated environment:

~~~powershell
.\.venv-price-pilot\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
.\.venv-price-pilot\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
~~~

In a second terminal, run `npm.cmd --prefix frontend run dev -- --port 5173 --strictPort`. Docker Compose runs PostgreSQL and applies the same migrations. The backend image includes the model and dataset from `original_ml/`. Check `/api/v1/health` and `/api/v1/models/status` after startup.

## Vercel Hobby and Supabase Free

The Vercel project uses the repository root. Vite builds `frontend/` and Vercel routes `/api/v1/*` to the Python 3.12 FastAPI function in `api/index.py`. Keep `VITE_API_URL` unset for same-origin requests and HTTP-only session cookies. The function includes the original forest, training CSV and font. The forest and CSV are checked against their original SHA-256 digests before use. [Vercel Python runtime](https://vercel.com/docs/functions/runtimes/python)

1. Create a dedicated project in a **Supabase Free** organization. In the project settings, turn off the Data API, since this application accesses PostgreSQL directly from FastAPI. Keep the database password in a password manager. [Supabase connections](https://supabase.com/docs/guides/database/connecting-to-postgres)
2. Use the **Session pooler** connection on port 5432 for migrations. Inject it as `PILOT_DATABASE_URL` in a temporary shell or migration job and require TLS. From the repository root run `python -m alembic -c backend/alembic.ini upgrade head`, followed by `python -m alembic -c backend/alembic.ini current`. Revision `0002` protects the application tables against access from Supabase API roles. Release the migration credentials from the environment when finished.
3. In the Vercel project, set `PILOT_DATABASE_URL` as a **sensitive** backend environment variable using the Supabase **Transaction pooler** on port 6543. Use a TLS connection string and percent-encode special characters in the password. Keep the URL out of `VITE_*` variables, CLI arguments, workflow output and Git. The function uses Supavisor without a second connection pool and disables psycopg prepared statements in transaction mode.
4. Set the remaining Vercel variables in the table. Enable Large Functions with Fluid compute so the Python dependencies, including SHAP, fit in the build. Set exact HTTPS origins for each deployment that needs to accept writes. [Vercel Large Functions](https://vercel.com/changelog/vercel-functions-can-now-be-up-to-5-gb-in-package-size)
5. Use the authenticated Vercel CLI at the repo root. Stage a production build with `vercel deploy --prod --skip-domain`, then use `vercel promote <deployment>` to point the public domain at the verified build. Use the same deploy path for both frontend and backend. The existing GitHub workflow checks the PostgreSQL migration, backend, frontend and browsers. Run its manual production smoke job after promotion.

| Vercel variable | Value |
| --- | --- |
| `PILOT_ENVIRONMENT` | `production` |
| `PILOT_ORIGINS` | `["https://price-pilot-2.vercel.app"]` |
| `PILOT_SECURE_COOKIES` | `true` |
| `PILOT_SERVERLESS` | `true` |
| `PILOT_GUEST_ONLY` | `false` with migrated PostgreSQL |
| `PILOT_FORECAST_ADAPTER` | `age-mileage` enables the historical age-and-distance scenario |
| `PILOT_LLM_URL` | `https://generativelanguage.googleapis.com/v1beta` |
| `PILOT_LLM_MODEL` | `gemma-4-31b-it` on the free hosted Gemma tier |
| `PILOT_LLM_KEY` | Sensitive backend variable with the existing Gemini API key |
| `VERCEL_SUPPORT_LARGE_FUNCTIONS` | `1` |
| `OPENBLAS_NUM_THREADS` and `OMP_NUM_THREADS` | `1` |

For a guest-only deployment, set `PILOT_GUEST_ONLY=true` and use `sqlite:////tmp/price-pilot-guest.sqlite3` as `PILOT_DATABASE_URL`. The temporary database does not store accounts or user research. Move to the transaction pooler URL and set guest-only mode to false after verifying the migration.

Smoke-test `/api/v1/health`, `/api/v1/models/status` and the public one-click valuation. Then check registration, sign-in, saving a valuation and comparison, signing out, and signing back in to reopen the saved data. On Windows, set `$env:PILOT_E2E_URL='https://price-pilot-2.vercel.app'` and run `npm.cmd --prefix frontend run test:e2e`. Set `PILOT_E2E_GUEST_ONLY=true` only while account storage is disabled. Run the account suite against a deployment where creating a synthetic QA account is permitted. Set `PILOT_E2E_LIVE_PROVIDERS=true`, or enable the `live_providers` workflow dispatch input, to exercise the age-and-distance scenario and test actual Gemma guidance and tool calling within the free quota.

## Operations

The API logs prediction latency, version and batch count, and records service errors. Run database migrations once per release. Vercel workers serve guests without a database connection and open pooled PostgreSQL connections when account data is required. API rate limits are per process. Supabase Free projects can pause after inactivity. Vercel Hobby is subject to usage quotas. Damage upload dependencies and assets are excluded from the production build. The application accepts only its own Vercel-generated HTTPS origin alongside explicitly configured origins. Review the provider documentation before enabling a future model. [Vercel function limits](https://vercel.com/docs/functions/limitations)
