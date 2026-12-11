# Backup verification

## Source and models

The public PRICE-PILOT repository holds the application source, migrations, configuration templates, verified production forest and source CSV, notebooks, original report assets and training code. Run `python scripts/verify_artifacts.py` to confirm the tracked hashes before serving.

The owner-only research backup was cloned independently and all 21 ZIP members matched the committed manifest. The ZIP is 6,522,076 bytes and includes the trusted trained pipeline, preprocessing, schema, calibration, comparison metrics and all ten figures. The pinned manifest identifies the backup repository, exact commit, ZIP SHA-256 and member hashes. The original Random Forest training notebook was also restored byte-for-byte from the private repository. The new pipeline loaded in an isolated Scikit-learn 1.9.0 venv and returned a finite single-car result. Electric input was rejected as intended. [Artifact manifest](MODEL_ARTIFACT_MANIFEST.json)

The project tree used approximately 4.71 GiB of apparent file size at the time of review. The measurement includes about 2.66 GiB of temporary runtime work and 1.08 GiB in the package cache. Shared links, compressed files and filesystem allocation can change the recovered disk space.

A separate GitHub source clone installed CPython 3.12.13 and the full backend and locked frontend dependencies. The artifact verifier checked both the tracked production artifacts and the freshly cloned private research bundle. Backend tests passed 15/15, frontend tests passed 3/3, and the production frontend build completed. No training ran during recovery.

## Database and credentials

The PostgreSQL schema can be restored from Alembic migrations. A live application test of saved records does not produce a restorable database backup. The operator must separately verify an encrypted Supabase logical dump and test it on an authorized isolated database. Sensitive Vercel settings remain on the project and need an operator-controlled recovery copy. [Restore instructions](RESTORE_PROJECT.md)

The code and model restoration succeeded. Keep the existing local project until the production data backup and isolated database restore are verified.
