# Restore PRICE-PILOT

Use Git, Python 3.12, Node.js 22 and npm. Start in a fresh work directory.

```sh
git clone https://github.com/Divyansh-114/PRICE-PILOT.git
cd PRICE-PILOT
python -m venv .venv-price-pilot
# Windows PowerShell
.\.venv-price-pilot\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
.\.venv-price-pilot\Scripts\python.exe scripts/verify_artifacts.py
.\.venv-price-pilot\Scripts\python.exe -m pytest backend/tests -q
npm ci --prefix frontend
npm run build --prefix frontend
npm test --prefix frontend
npm exec --prefix frontend -- playwright install chromium
```

The tracked `original_ml/` directory provides the active model, the historical training snapshot, the attribution notice, and checksums. You can start the application in the new venv with [Start-PricePilot.ps1](scripts/Start-PricePilot.ps1). On Linux and macOS, activate the new venv, run `python -m uvicorn app.main:app --app-dir backend` in one shell, and `npm run dev --prefix frontend` in another. An empty SQLite database initializes from migrations.

The optional research pipeline and its calibration data are stored in the owner's private backup. Authenticate `gh` as an authorized reader. Clone the private backup repository listed in [MODEL_ARTIFACT_MANIFEST.json](MODEL_ARTIFACT_MANIFEST.json), check out its pinned commit, and use the tracked ZIP. Verify it with `python scripts/verify_artifacts.py --research-zip /path/to/price-pilot-listings-export.zip` before unpacking. You can separately verify the original training notebook in the private archive using `--original-notebook` with its downloaded path. The candidate is research only and needs Scikit-learn 1.9.0. Restoring it does not change the active production model.

For a hosted recovery, link the existing Vercel project and reuse sensitive backend configuration from the project owner's account. Copy [.env.example](.env.example) for local overrides. Keep production secrets in Vercel and their recovery copies in the owner's password manager.

Production records are separate. Use the Supabase owner's authenticated connection and a TLS session pooler for a logical export. Store credentials in a local PostgreSQL password file with owner-only access. Use a protected PostgreSQL service file to provide connection details outside the repository. Export the application data into a private location and encrypt the archive with owner-controlled credentials before storing it remotely.

An operator with PostgreSQL client tools can verify a data-only restore with the following commands. Configure the two example service names first. The destination must be a separate, empty PostgreSQL database with the PRICE-PILOT Alembic migrations applied. Finish by verifying record totals and test account history locally.

```sh
pg_dump --dbname="service=pilot_backup_source" --format=custom --data-only --schema=public --exclude-table=public.alembic_version --file=pilot-data.dump
pg_restore --list pilot-data.dump
pg_restore --dbname="service=pilot_backup_test" --exit-on-error --single-transaction pilot-data.dump
```

A hosting service account is not needed to restore the model or source. A production database export and restore still require authorized database access. [Supabase Free backup guidance](https://supabase.com/docs/guides/platform/backups) · [Supabase CLI backup guide](https://supabase.com/docs/guides/platform/migrating-within-supabase/backup-restore)

[Deployment and migrations](docs/DEPLOYMENT.md) · [Backup verification](BACKUP_VERIFICATION.md)
