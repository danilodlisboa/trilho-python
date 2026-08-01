# CHANGELOG_MEMORY.md

Chronological record of major technical milestones, architectural updates, and context changes for **Trilho**.

## [1.0.0] - 2026-08-01
### Added
- Initial project specification and implementation plan created in `prompt.md`.
- Configured Python 3.14 compatible stack: FastAPI, Motor, Beanie ODM, PyJWT, pwdlib[bcrypt], Jinja2, HTMX, Tailwind CSS, Lucide icons, Sortable.js.
- Defined root `AGENTS.md` and structured `docs/memory/` memory model.
- Converted all documentation file links across `README.md` and project docs from absolute paths to relative paths.
- Added board settings modal, inline title editing, and HTMX delete board actions in header & sidebar list.
- Implemented and executed 13 automated unit, integration, and E2E Web tests covering Board CRUD, Card Main Props, and Card Internal Checklist Props.
- Fixed card modal form submission to defer updates until 'Close & Save' click, and added HTTP 303 fallback for non-HTMX form submissions.
- Created `tools/` package: moved database seed script to [`tools/seed.py`](tools/seed.py) and added database cleanup script [`tools/clean.py`](tools/clean.py).
- Configured production multi-stage [`Dockerfile`](Dockerfile), [`.dockerignore`](.dockerignore), non-root user execution, and remote tools execution block (`ENVIRONMENT=production`).
- Simplified containerized workflow by removing `docker-compose.yml` and using native `docker run --env-file .env` commands with external MongoDB Atlas.
- Removed automated `--set-env-vars` from deployment scripts, specifying manual environment variable configuration via Cloud Console / Secret Manager.
- Created interactive deployment tool script [`tools/deploy_gcp.py`](tools/deploy_gcp.py).
- Updated default GCP deployment region to `southamerica-east1` (São Paulo, Brazil).
- Simplified GCP Cloud Run deployment in [`tools/deploy_gcp.py`](tools/deploy_gcp.py) and [`README.md`](README.md) using default GCP source builds (`gcloud run deploy --source .`), eliminating manual Artifact Registry repository creation.
- Configured explicit CPU (1 vCPU), Memory (512Mi), Min Instances (0), Max Instances (10), Concurrency (80), Timeout (300s), and Startup CPU Boost flags in [`tools/deploy_gcp.py`](tools/deploy_gcp.py).
- Created [`.gcloudignore`](.gcloudignore) matching [`.dockerignore`](.dockerignore) rules to block upload of `.env`, `tools/`, `tests/`, `.venv`, and temporary files during GCP Cloud Run deployments.
- Updated [`tools/deploy_gcp.py`](tools/deploy_gcp.py) to automatically parse local `.env` file and inject environment variables (`MONGODB_URL`, `DATABASE_NAME`, `SECRET_KEY`, etc.) directly into GCP Cloud Run during deployment.
- Added `certifi` dependency and updated [`app/core/database.py`](app/core/database.py) to supply `tlsCAFile=certifi.where()` for Motor/Beanie ODM, resolving MongoDB Atlas SSL handshake failures (`SSL: TLSV1_ALERT_INTERNAL_ERROR`) in Linux container environments.
