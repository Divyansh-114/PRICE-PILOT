# Architecture and API

~~~mermaid
flowchart LR
  A[Browser] --> B[React and Vite]
  B --> C[FastAPI /api/v1]
  C --> D[(PostgreSQL)]
  C --> E[Original Random Forest]
  E --> F[Notebook preprocessing]
  E --> G[Tree SHAP]
  C --> H[Historical market and recommendation adapters]
  C --> I[Forecast, damage, interval and LLM adapters]
  C --> J[ReportLab PDF generator]
~~~

## Application boundaries

- React Router handles browser navigation. TanStack Query manages requests and cache invalidation. React Hook Form and Zod validate vehicle entry. Recharts renders historical and calculated values.
- FastAPI validates requests with Pydantic. It delegates inference, analytics and calculators to separate modules. Provider factories load optional adapters once on application startup.
- SQLAlchemy persists users, sessions, preferences, vehicles, predictions, saved vehicles, deal assessments, comparisons, chats and model/dataset metadata. Alembic owns the production schema.
- Argon2id hashes passwords. The server stores SHA-256 digests of random session tokens, checks expiry, and scopes private records by user ID. Mutation requests from browsers are checked against the origin allowlist.

## API routes

Open `/docs` or `/openapi.json` on the backend for full schemas. All application paths below use the prefix `/api/v1`.

| Group | Routes |
| --- | --- |
| Service | GET `/health`, `/models/status`, `/models/telemetry`, `/dashboard` |
| Account | POST `/auth/register`, `/auth/login`, `/auth/logout`; GET/PATCH `/auth/me` |
| Valuations | GET `/vehicles/options`, `/vehicles/catalogue`; POST `/predict`, `/explain`, `/deal/analyze` |
| Garage | GET `/predictions/history`, `/predictions/{id}`, `/vehicles/saved`; POST `/vehicles/save`; DELETE `/vehicles/saved/{id}` |
| Reports | POST `/reports` for a guest report; GET `/reports/{id}` for a private report |
| Comparison | POST `/compare`; GET `/comparisons` |
| Research | POST `/recommend`; GET `/market/overview`, `/market/trends` |
| Future providers | POST `/depreciation/predict`, `/damage/detect`, `/chat`; GET `/chat/sessions`, `/chat/sessions/{id}` |
| Calculators | POST `/calculators/emi`, `/calculators/ownership` |

Guests can access the calculators, historical insights, public valuations and public reports. Private resources require the account cookie. Unavailable providers return HTTP 503 with a reason and leave the other tools usable. Validation failures use HTTP 422 with a message and, for schema errors, per-field details.
