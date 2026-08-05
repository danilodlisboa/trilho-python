# CHANGELOG_MEMORY.md

Chronological record of major technical milestones, architectural updates, and context changes for **Trilho**.

## [1.3.0] - 2026-08-05
### Architectural Upgrade
- **Service Layer Pattern Implementation (`app/services/`)**:
  - Created [`app/services/board_service.py`](app/services/board_service.py) encapsulating board creation, settings updates, member invitations, acceptance/decline, and cascade board deletion (deleting cards, columns, and board-scoped custom field definitions).
  - Created [`app/services/card_service.py`](app/services/card_service.py) encapsulating card creation, assignee membership validation, auto-attaching board default custom fields, position reordering, and updating details.
  - Created [`app/services/custom_field_service.py`](app/services/custom_field_service.py) encapsulating custom field definition creation, default status toggling, and bulk default field updates.
  - Created [`app/services/auth_service.py`](app/services/auth_service.py) encapsulating user registration, authentication, email verification, and password recovery.
- **Unified Controller Architecture (`app/web/`)**:
  - Moved drag-and-drop move endpoints (`POST /board/cards/{card_id}/move` and `POST /board/columns/{column_id}/move`) into [`app/web/board.py`](app/web/board.py).
  - Updated [`app/static/js/kanban.js`](app/static/js/kanban.js) drag-and-drop fetch calls to target `/board/...` endpoints.
  - Created [`app/web/deps.py`](app/web/deps.py) to decouple web authentication dependencies from `app/api/`.
  - Removed all legacy `/api/v1` router imports and inclusions from [`app/main.py`](app/main.py).
  - Added `POST /token` endpoint returning `TokenResponse` (`access_token`, `token_type: bearer`) for external API clients, Insomnia, Postman, and CLI integrations.
  - Deprecated legacy `app/api/` folder and updated web test suite in [`tests/test_web/test_views.py`](tests/test_web/test_views.py).

## [1.2.0] - 2026-08-05
### Added & Improved
- **Account Email Verification Feature**:
  - Added `is_verified: bool = False` to [`User`](app/models/user.py) model and Pydantic schemas in [`app/schemas/auth.py`](app/schemas/auth.py).
  - Implemented `create_email_verification_token` and `decode_email_verification_token` using 24-hour signed JWT tokens in [`app/core/security.py`](app/core/security.py).
  - Added `send_verification_email` in [`app/core/email.py`](app/core/email.py) for account activation links via Resend API / SMTP / console log.
  - Implemented `/verify-email` and `/resend-verification` Web routes in [`app/web/auth.py`](app/web/auth.py) and REST API endpoints (`/api/v1/auth/verify-email`, `/api/v1/auth/resend-verification`) in [`app/api/v1/auth.py`](app/api/v1/auth.py).
  - Updated login handlers to block authentication for unverified accounts (`403 Forbidden`).
  - Created [`app/templates/auth/resend_verification.html`](app/templates/auth/resend_verification.html), updated [`app/templates/auth/login.html`](app/templates/auth/login.html) and [`app/templates/auth/register.html`](app/templates/auth/register.html), and updated [`tools/seed.py`](tools/seed.py) to mark demo users `is_verified=True`.
  - Added integration test suite [`tests/test_api/test_email_verification.py`](tests/test_api/test_email_verification.py).
- **PyJWT Password Recovery via Email Feature**:
  - Implemented `create_password_reset_token` and `decode_password_reset_token` using 15-minute JWT tokens in [`app/core/security.py`](app/core/security.py).
  - Added async email dispatch module [`app/core/email.py`](app/core/email.py) supporting Resend REST API, SMTP, and local development console log fallbacks.
  - Added Web routes (`/forgot-password`, `/reset-password`) in [`app/web/auth.py`](app/web/auth.py) and REST API endpoints (`/api/v1/auth/forgot-password`, `/api/v1/auth/reset-password`) in [`app/api/v1/auth.py`](app/api/v1/auth.py).
  - Created templates [`app/templates/auth/forgot_password.html`](app/templates/auth/forgot_password.html) and [`app/templates/auth/reset_password.html`](app/templates/auth/reset_password.html), and added a "Forgot password?" link to [`app/templates/auth/login.html`](app/templates/auth/login.html).
  - Added comprehensive unit and integration test suite [`tests/test_api/test_password_recovery.py`](tests/test_api/test_password_recovery.py).
  - Updated [`.env.example`](.env.example) and [`docs/03_AUTHENTICATION.md`](docs/03_AUTHENTICATION.md) with Resend API / SMTP configuration guidance and `onboarding@resend.dev` testing domain documentation.
- **Default Custom Fields Management & Auto-Attachment Feature**:
  - Added `is_default: bool = False` and `default_value: Optional[str] = None` to [`CustomFieldDefinition`](app/models/custom_field.py) and Pydantic schemas in [`app/schemas/custom_field.py`](app/schemas/custom_field.py).
  - Implemented automatic default fields attachment on card creation in REST API ([`app/api/v1/cards.py`](app/api/v1/cards.py)) and Web UI ([`app/web/board.py`](app/web/board.py)).
  - Created Default Fields Management Modal ([`app/templates/partials/default_fields_modal.html`](app/templates/partials/default_fields_modal.html)) with inline field creation panel (`+ Add Field Form`) and Web controllers (`/board/{board_id}/default-fields/...`).
  - Added Default Fields sidebar section with tag badges, type indicators, default value previews, and management modal trigger in [`app/templates/board/index.html`](app/templates/board/index.html).
  - Fixed `NameError: name 'board_index_web' is not defined` and added `HX-Refresh: true` header in `save_default_fields_web` in [`app/web/board.py`](app/web/board.py).
  - Wrapped [`app/static/js/kanban.js`](app/static/js/kanban.js) in an IIFE initialization guard (`if (window.trilhoKanbanModuleLoaded) return;`), preventing `Uncaught SyntaxError: Identifier 'isCanvasDragging' has already been declared` if scripts are re-evaluated.
  - Added REST API endpoint `PATCH /api/v1/custom-fields/{field_id}/default` in [`app/api/v1/custom_fields.py`](app/api/v1/custom_fields.py).
  - Added unit/integration tests in [`tests/test_api/test_custom_fields.py`](tests/test_api/test_custom_fields.py) and [`tests/test_web/test_custom_fields_web.py`](tests/test_web/test_custom_fields_web.py).
- **Card Assignee Board Link Resolution Fix**:
  - Fixed `AttributeError: 'Link' object has no attribute 'fetch_all_links'` in [`app/web/board.py`](app/web/board.py) (`update_card_web`) and [`app/api/v1/cards.py`](app/api/v1/cards.py) (`update_card`) by invoking `await card.fetch_all_links()` prior to dereferencing `card.board_id`.
- **Database Utility Scripts Enhancements & Target Database Parameterization**:
  - Updated [`tools/clean.py`](tools/clean.py) and [`tools/seed.py`](tools/seed.py) to accept an optional `db_name` parameter (and CLI positional argument, e.g. `python -m tools.seed trilho_test`), enabling wiping and seeding specific databases (`trilho_test` or `trilho_prod`).
  - Fixed model imports in [`tools/seed.py`](tools/seed.py) (`Board`, `Card`, `Column`, `CustomFieldDefinition`, `User`).
  - Added `CustomFieldDefinition` collection purging and seeded demo board-scoped custom fields (`Environment`, `Story Points`) bound to `board1`.
- **Board-Scoped Custom Field Architecture & Cross-Board Security Isolation**:
  - Refactored [`CustomFieldDefinition`](app/models/custom_field.py) to bind custom field definitions to a specific board (`board_id: Link[Board]`) instead of user level (`user_id`).
  - Updated Pydantic schemas in [`app/schemas/custom_field.py`](app/schemas/custom_field.py) (`CustomFieldCreate` & `CustomFieldResponse`) to include `board_id: str`.
  - Enforced strict board membership validation (`403 Forbidden` if not owner or member) across REST API endpoints ([`app/api/v1/custom_fields.py`](app/api/v1/custom_fields.py)) and Web UI controllers ([`app/web/board.py`](app/web/board.py)).
  - Enforced cross-board isolation check preventing attachment of custom fields from one board to cards on another board (`400 Bad Request`).
  - Updated API integration tests ([`tests/test_api/test_custom_fields.py`](tests/test_api/test_custom_fields.py)) and Web UI HTMX tests ([`tests/test_web/test_custom_fields_web.py`](tests/test_web/test_custom_fields_web.py)), adding security test `test_cross_board_custom_field_isolation`.
- **Per-Board Scroll Preservation & Canvas Panning Fixes**:
  - Implemented per-board scroll state tracking using `sessionStorage` key `trilho_board_scroll_${boardId}` in [`app/static/js/kanban.js`](app/static/js/kanban.js).
  - Added `data-board-id` attribute to `#columns-container` in [`app/templates/partials/columns_container.html`](app/templates/partials/columns_container.html) to accurately detect board switching and force top-left (`0, 0`) scroll alignment on newly opened boards.
  - Refactored `initDragToScroll` canvas panning in [`app/static/js/kanban.js`](app/static/js/kanban.js) to use document-level event delegation (`document.addEventListener('mousedown')`), ensuring drag-to-scroll canvas panning works continuously across HTMX swaps and board navigation.
- **Frontend HTML, CSS, and JS Architecture Refactoring**:
  - Extracted inline CSS styles from templates into [`app/static/css/styles.css`](app/static/css/styles.css) (sidebar contracted state, custom scrollbars, transitions, animations).
  - Modularized JavaScript into standalone ES6 static modules in [`app/static/js/`](app/static/js/): [`app.js`](app/static/js/app.js) (icons, toasts, HTMX events), [`sidebar.js`](app/static/js/sidebar.js) (sidebar collapse & drawer), [`column.js`](app/static/js/column.js) (inline column edit), [`custom_fields.js`](app/static/js/custom_fields.js) (modal options), and [`kanban.js`](app/static/js/kanban.js) (Sortable.js drag-and-drop & canvas drag-to-scroll panning).
  - Cleaned up [`app/templates/base.html`](app/templates/base.html), [`app/templates/board/index.html`](app/templates/board/index.html), and [`app/templates/partials/custom_field_modal.html`](app/templates/partials/custom_field_modal.html) by removing all inline CSS and JS blocks.
- **Datetime Selection for Card Due Dates**:
  - Updated card modal due date control in [`app/templates/partials/card_modal.html`](app/templates/partials/card_modal.html) from standard date picker (`<input type="date">`) to HTML5 datetime picker (`<input type="datetime-local">`) formatted as `%Y-%m-%dT%H:%M`, enabling full date and time selection for task deadlines.
  - Updated card badge rendering in [`app/templates/partials/columns_container.html`](app/templates/partials/columns_container.html) to display time along with the date (`%b %d, %H:%M`).
- **Automatic Documentation & Memory Maintenance Directive**:
  - Updated [`AGENTS.md`](AGENTS.md) and [`docs/memory/USER_DIRECTIVES.md`](docs/memory/USER_DIRECTIVES.md) to mandate that AI agents automatically update project documentation (`README.md`, `docs/*`) and memory logs (`docs/memory/*`) on every significant code or architectural change.
- **Token Usage Counter & Ledger**:
  - Created [`tools/token_counter.py`](tools/token_counter.py) Python utility to count tokens across codebase files and record session usage broken down by task category and AI model.
  - Created [`docs/memory/TOKEN_USAGE.md`](docs/memory/TOKEN_USAGE.md) project memory log tracking cumulative prompt tokens, completion tokens, and estimated cost in USD.
- **Custom Field Management System**:
  - Created [`app/models/custom_field.py`](app/models/custom_field.py) defining `CustomFieldDefinition` (`user_id`, `name`, `field_type`, `options`) Beanie document and embedded `CustomFieldValue` model.
  - Added `custom_fields` embedded list to [`app/models/card.py`](app/models/card.py).
  - Created decoupled REST API routes in [`app/api/v1/custom_fields.py`](app/api/v1/custom_fields.py) (`/api/v1/custom-fields`).
  - Added HTMX modal partial [`app/templates/partials/custom_field_modal.html`](app/templates/partials/custom_field_modal.html) with dynamic option text inputs for `select` type.
  - Fixed HTMX target error by setting `hx-target="#card-modal"` and `hx-swap="outerHTML"` on forms and attach/detach buttons in [`app/templates/partials/custom_field_modal.html`](app/templates/partials/custom_field_modal.html) and [`app/templates/partials/card_modal.html`](app/templates/partials/card_modal.html).
  - Implemented REST integration tests in [`tests/test_api/test_custom_fields.py`](tests/test_api/test_custom_fields.py) and Web UI HTMX lifecycle tests in [`tests/test_web/test_custom_fields_web.py`](tests/test_web/test_custom_fields_web.py).
  - Added custom fields badges rendering on board card items in [`app/templates/partials/columns_container.html`](app/templates/partials/columns_container.html), displaying attached custom field names and values directly on Kanban board cards.
- **Test Suite & API Route Fixes**:
  - Added missing `GET /api/v1/columns/?board_id={board_id}` (`list_columns`) endpoint to [`app/api/v1/columns.py`](app/api/v1/columns.py).
  - Updated `setup_test_database` fixture in [`tests/conftest.py`](tests/conftest.py) to drop/clear MongoDB collections between test runs for complete test isolation.
  - Updated `setup_board_with_columns` helper and fixed `col_ids[:3]` tuple unpacking in [`tests/test_api/test_columns.py`](tests/test_api/test_columns.py).
  - Corrected column creation Web form route in [`tests/test_web/test_custom_fields_web.py`](tests/test_web/test_custom_fields_web.py) from `/columns/add?board_id=` to `/columns/create` with form payload and redirect following.
- **Mandatory Comprehensive Testing Directive**:
  - Updated [`AGENTS.md`](AGENTS.md) and [`docs/memory/USER_DIRECTIVES.md`](docs/memory/USER_DIRECTIVES.md) to mandate that AI agents must write and verify all project test suite types (`test_api` and `test_web`) for any new feature or critical feature modification.

## [1.1.0] - 2026-08-03
### Added & Improved
- **Inline Column Title Editing**: Enabled instant inline column title editing directly within column headers (`enableColumnTitleEdit` & `cancelColumnTitleEdit` JS handlers) with `POST /columns/{column_id}/title` web route.
- **Column Reordering & Drag-and-Drop**:
  - Implemented REST API column move endpoint (`PATCH /api/v1/columns/{column_id}/move`) accepting `ColumnMove` schema to re-index column order across boards.
  - Integrated **Sortable.js** horizontal column drag-and-drop (`group: 'kanban-columns'`, handle `.column-header`) with automatic asynchronous backend persistence.
  - Added global `window.isColumnDragging` state flag to prevent accidental inline editing execution during drag gestures.
- **Strict Board Owner Authorization**: Enforced backend authorization (`403 Forbidden`) and frontend conditional rendering for board title editing, board settings, member removal, and board deletion—restricting actions strictly to board owners (`owner_id`).
- **Card Assignee Access Restriction**: Enforced that card assignees (`assignee_id`) must be accepted/confirmed board members (`400 Bad Request` if unconfirmed or non-member).
- **Collapsible Responsive Sidebar & Board Layout**:
  - Implemented collapsible desktop sidebar (`w-64` to `w-4.5rem` icon-only mode) with `localStorage` state persistence (`sidebar_contracted`).
  - Added off-canvas mobile drawer (`-translate-x-full` to `translate-x-0`) with backdrop overlay (`#sidebar-backdrop`) and hamburger menu toggle.
  - Implemented flexible vertical column height (`h-fit max-h-full items-start`) and smooth-scroll canvas panning.

## [1.0.0] - 2026-08-01
### Added
- Initial project specification and implementation plan created in `prompt.md`.
- Configured Python 3.14 compatible stack: FastAPI, Motor, Beanie ODM, PyJWT, pwdlib[bcrypt], Jinja2, HTMX, Tailwind CSS, Lucide icons, Sortable.js.
- Defined root `AGENTS.md` and structured `docs/memory/` memory model.
- Converted all documentation file links across `README.md` and project docs from absolute paths to relative paths.
- Added board settings modal, inline title editing, and HTMX delete board actions in header & sidebar list.
- Implemented and executed automated unit, integration, and E2E Web tests covering Board CRUD, Card Main Props, Card Internal Checklist Props, Board Invitations, Owner Security Enforcement, and Responsive Contracting Sidebar.
- Fixed card modal form submission to defer updates until 'Close & Save' click, and added HTTP 303 fallback for non-HTMX form submissions.
- Created `tools/` package: moved database seed script to [`tools/seed.py`](tools/seed.py) and added database cleanup script [`tools/clean.py`](tools/clean.py).
- Configured production multi-stage [`Dockerfile`](Dockerfile), [`.dockerignore`](.dockerignore), non-root user execution, and remote tools execution block (`ENVIRONMENT=production`).
- Simplified containerized workflow by removing `docker-compose.yml` and using native `docker run --env-file .env` commands with external MongoDB Atlas.
- Removed automated `--set-env-vars` from deployment scripts, specifying manual environment variable configuration via Cloud Console / Secret Manager.
- Created interactive deployment tool script [`tools/deploy_gcp.py`](tools/deploy_gcp.py).
- Updated default GCP deployment region to `southamerica-east1` (São Paulo, Brazil).
- Simplified GCP Cloud Run deployment in [`tools/deploy_gcp.py`](tools/deploy_gcp.py) and [`README.md`](README.md) using default GCP source builds (`gcloud run deploy --source .`), eliminating manual Artifact Registry repository creation.
- Configured explicit CPU (1 vCPU), Memory (512Mi), Min Instances (0), Max Instances (1), Concurrency (30), Timeout (30s), and Startup CPU Boost flags in [`tools/deploy_gcp.py`](tools/deploy_gcp.py).
- Created [`.gcloudignore`](.gcloudignore) matching [`.dockerignore`](.dockerignore) rules to block upload of `.env`, `tools/`, `tests/`, `.venv`, and temporary files during GCP Cloud Run deployments.
- Updated [`tools/deploy_gcp.py`](tools/deploy_gcp.py) to automatically parse local `.env` file and inject environment variables (`MONGODB_URL`, `DATABASE_NAME`, `SECRET_KEY`, `GCP_PROJECT_ID`, `GCP_REGION`, etc.) directly into GCP Cloud Run during deployment.
- Added `certifi` dependency and updated [`app/core/database.py`](app/core/database.py) to supply `tlsCAFile=certifi.where()` for Motor/Beanie ODM, resolving MongoDB Atlas SSL handshake failures (`SSL: TLSV1_ALERT_INTERNAL_ERROR`) in Linux container environments.
- Performed security audit & hardening across application:
  - Enforced environment-aware `secure` flag on JWT session cookies (`secure=_is_production`).
  - Implemented strict startup validation for `SECRET_KEY` in production, refusing startup if missing or empty.
  - Rotated development `SECRET_KEY` to a cryptographically generated 48-byte key.
  - Removed pre-filled password and email credentials from login form HTML template.
  - Added `CORSMiddleware` in [`app/main.py`](app/main.py) to block unauthorized cross-origin requests in production.
  - Disabled OpenAPI Swagger UI (`/docs`) and ReDoc (`/redoc`) in production.
  - Conditionally excluded `/api/v1/seed` endpoint in production environments.
  - Fixed Dockerfile `HEALTHCHECK` command to properly import `os` and verify `/login` route.
  - **Enforced Strict Board Owner Authorization in Backend & Frontend**: `PUT /api/v1/boards/{id}`, `DELETE /api/v1/boards/{id}`, `/board/{id}/title`, `/board/{id}/settings`, `/board/{id}` delete, and member removal endpoints strictly require board owner identity (`str(board.owner_id.id) == str(current_user.id)`), blocking non-owner members (`403 Forbidden`). Enforced board access check on `get_board`. On the frontend UI ([`app/templates/board/index.html`](app/templates/board/index.html)), the editable title form, settings button, and delete buttons in the header, sidebar, and settings modal are conditionally rendered ONLY for the board owner; non-owners see static title text and a "View Board Members" button.
  - **Strict Card Assignee Filtering**: Enforced that only confirmed/accepted board members (owner + accepted `member_ids`) are passed to [`card_modal.html`](app/templates/partials/card_modal.html) and header filter dropdowns, and validated on card creation/update endpoints (`400 Bad Request` if unconfirmed user is passed).
- **UX Flexible Contracting Sidebar & Casual Mobile Enhancements**:
  - Implemented collapsible sidebar contracting on desktop (`w-64` to `w-4.5rem`), hiding labels (`.sidebar-hide-contracted`) and showing icons only.
  - Added sidebar toggle button in sidebar header with smooth CSS transitions and `localStorage` state persistence (`sidebar_contracted`).
  - Implemented casual mobile access drawer: sidebar slides in off-canvas (`-translate-x-full` to `translate-x-0`) with backdrop overlay (`#sidebar-backdrop`) and mobile hamburger menu toggle button in header.
  - Made column container widths responsive (`w-[85vw] sm:w-80`) for effortless swipeable touch navigation on smartphones and tablets.
- Implemented UX Drag-to-Scroll Canvas Panning: clicking and dragging empty canvas space smooth-scrolls horizontal and vertical board views (`scrollLeft` / `scrollTop`) with `cursor-grab` visual feedback.
- Implemented Flexible Vertical Column Heights: columns scale dynamically (`h-fit max-h-full items-start`) based on card count, with internal vertical scrolling capping at viewport height.
- Implemented Board User Invitation Management System:
  - Added `BoardInvitation` model embedded in `Board` (`invitations: List[BoardInvitation]`).
  - Implemented owner invitation workflow via email in Board Settings Modal.
  - Added pending user tags (`'pending'`) and email display for unconfirmed invitees.
  - Implemented "Pending Invitations" sidebar list for invited users with Accept / Decline form actions.
  - Added owner ability to remove members or cancel pending invitations.
