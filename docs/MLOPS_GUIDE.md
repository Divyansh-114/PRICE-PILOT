# PRICE-PILOT MLOps guide

## Versioning and recovery

Pin the source commit, model version and SHA-256, dataset checksum, feature schema and library versions. A checksum detects a changed byte. Trust is established separately through an approved source and exact manifest. Deserialize only reviewed artifacts, preferably inside a minimal isolated process. The private archive preserves research pipeline bytes and calibration inputs without retraining. `scripts/verify_artifacts.py` checks that restored copies match the manifest.

## Delivery and validation

GitHub Actions provisions PostgreSQL, applies Alembic migrations and runs Python, JavaScript and browser tests. The public app uses React on Vercel, a Vercel Python function, and Supabase's transaction pooler. Build before staging. Test the staged deployment with its own environment and explicit write origin. Verify that responses identify the expected artifact, and retain the previous deployment ID before promotion. A model can only be a champion when evaluating its target and supported populations is justified.

## Monitoring

`backend/app/pricing.py` tracks request counts, out-of-range inputs and inference measurements in the worker. This telemetry resets with serverless workers. Record the provider version, small latency summaries, error type and deployment ID in aggregate monitoring. Keep raw request contents and credentials out of logs. Track rate limits and distinguish provider errors from authentication or bad inputs. Monitor distribution shifts in fleet and specs when dated data become available, and separate input drift from actual changes in error. An observed outcome is required to measure error drift.

## Incident exercise

Stage a fixture that returns a provider timeout. Verify that the frontend offers recovery and a standalone tool. Then simulate response schema drift and show how your tests catch it. Write the conditions for a controlled rollback to a known deployment ID. [Vercel Vercel Functions limits](https://vercel.com/docs/functions/limitations) · [Alembic tutorial](https://alembic.sqlalchemy.org/en/latest/tutorial.html)
