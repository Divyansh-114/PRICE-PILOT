# Architecture and API

~~~mermaid
flowchart LR
  A[Browser and account cookie] --> B[React and Vite on Vercel]
  B --> C[FastAPI Vercel Python Function]
  C --> D[(Supabase PostgreSQL via Supavisor)]
  C --> F[Validated specs and notebook preprocessing]
  F --> E[Original Random Forest]
  E --> G[Verified Tree SHAP]
  C --> H[Historical market and rule-based recommendations]
  C --> I[Gemma API with validated tool calls]
  C --> J[Reports and financial calculators]
  E --> K[Hypothetical age and mileage scenario]
  L[GitHub Actions] --> M[Build, Alembic and browser QA]
  M --> B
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
| Service | GET `/health`, `/models/status`, `/models/intelligence`, `/models/telemetry`, `/dashboard` |
| Account | POST `/auth/register`, `/auth/login`, `/auth/logout`; GET/PATCH `/auth/me` |
| Valuations | GET `/vehicles/options`, `/vehicles/catalogue`; POST `/predict`, `/explain`, `/deal/analyze` |
| Garage | GET `/predictions/history`, `/predictions/{id}`, `/vehicles/saved`; POST `/vehicles/save`; DELETE `/vehicles/saved/{id}` |
| Reports | POST `/reports` for a guest report; GET `/reports/{id}` for a private report |
| Comparison | POST `/compare`; GET `/comparisons` |
| Research | POST `/recommend`; GET `/market/overview`, `/market/trends` |
| Scenarios and assistant | POST `/depreciation/predict`, `/chat`; GET `/chat/sessions`, `/chat/sessions/{id}` |
| Calculators | POST `/calculators/emi`, `/calculators/ownership` |

Guests can access the calculators, historical insights, public valuations and public reports. Private resources require the account cookie. Unavailable providers return HTTP 503 with a reason and leave the other tools usable. Validation failures use HTTP 422 with a message and, for schema errors, per-field details.


## ML research workflow

~~~mermaid
flowchart LR
  A[Licensed archived listings] --> B[Audit and group identical inputs]
  B --> C[Grouped train, validation, calibration and test]
  C --> D[Pipeline tuning in hosted Colab]
  D --> E[Selection on validation MAE and resource gates]
  E --> F[Final internal holdout and separate calibration]
  F --> G[Artifact manifest, metrics and 300 DPI figures]
  G --> H[Model Intelligence and private recovery archive]
  I[Verified original forest] --> J[Active production estimate and Tree SHAP]
~~~
