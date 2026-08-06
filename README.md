# 🚀 Trilho - Pure Python & MongoDB Project Management App

**Trilho** is a modern, high-performance, Trello-like Kanban project management application built entirely in **Python** using **FastAPI**, **Jinja2 Templates**, **HTMX**, **Tailwind CSS**, **Lucide icons**, and **Sortable.js** for drag-and-drop interactivity, backed exclusively by **MongoDB**.

The project includes a **decoupled REST API** (`/api/v1/...`) with auto-generated OpenAPI/Swagger documentation (`/docs`) capable of serving mobile applications, web frontends, and external third-party integrations.

---

## 🛠️ Required Tech Stack (Actively Maintained & Python 3.14 Compatible)

- **Runtime & Environment Manager:** Python `3.14` / `3.12+` managed with **`uv`** (`pyproject.toml` + `uv.lock`)
- **Backend Framework:** FastAPI `^0.115.0` (ASGI Web Framework) + Uvicorn `^0.34.0`
- **Data Validation & Schemas:** Pydantic `^2.10.0`
- **Database & ODM:** MongoDB `v7.0+` with **Motor** `^3.6.0` (official async driver) & **Beanie ODM** `^1.27.0` (Pydantic-based async ODM)
- **Authentication:** JWT with `PyJWT ^2.10.0`, `OAuth2PasswordBearer`, and password hashing via `pwdlib[bcrypt] ^0.2.0`
- **Interactivity & State:** HTMX `^2.0.4` (dynamic page swaps, search filters, and modals without full reloads)
- **Drag & Drop:** Sortable.js `^1.15.6` (integrated via HTMX / REST API with immediate optimistic UI updates)
- **Styling & Icons:** Tailwind CSS `^4.0.0` (Dark Mode default) + Lucide icons (`lucide ^0.469.0`)
- **Testing Suite:** `pytest ^8.3.4`, `pytest-asyncio ^0.25.0`, `httpx ^0.28.1`, `pytest-playwright ^0.6.0`, `pytest-cov ^6.0.0`

---

## 📋 Features & Capabilities

- 🔐 **Authentication & Security Hardening:** User registration, login, JWT session generation, `secure` cookies (`secure=_is_production`), `CORSMiddleware`, strict `SECRET_KEY` validation on startup, and disabled Swagger docs in production.
- 🗄️ **MongoDB Schemas:** Single database engine with collections for `users`, `boards`, `columns`, `cards`, and embedded `checklist` / `invitations` items configured with `certifi` TLS CA bundles for cloud Atlas clusters.
- 💌 **User Invitations System:** Invite members by email, pending invitation tags (`'pending'`), sidebar pending invitations list with Accept / Decline flow, owner member management, and strict card assignee validation.
- 🔌 **Decoupled REST API:** Standalone REST endpoints (`/api/v1/...`) with interactive Swagger docs at `http://127.0.0.1:8000/docs` (in development).
- 🎛️ **Main Kanban Board:** Dynamic column CRUD, inline column title editing, flexible vertical column heights (`h-fit max-h-full`), card counters, and quick card creation.
- 🖱️ **Optimistic Drag-and-Drop:** Drag and drop cards vertically/cross-column or reorder columns horizontally using Sortable.js with automatic asynchronous position index persistence (`PATCH /api/v1/columns/{id}/move` & `/cards/{id}/move`).
- 🖐️ **Drag-to-Scroll Canvas Panning:** Click and drag on empty canvas space to pan horizontal and vertical board views with `cursor-grab` visual feedback.
- 🔍 **Real-Time Filters & Search:** Dynamic card filtering by title, description, priority (High/Medium/Low), and assignee.
- 📝 **Card Detail Modal:** Inline title & description editing, priority selector, due date & time picker (`<input type="datetime-local">`), interactive checklist with live progress bar ("2/5 completed"), assignee selector (restricted to accepted members), and deletion modal.
- 🎨 **Modular Static Assets Architecture:** Complete separation of presentation styling (`app/static/css/styles.css`) and client-side JavaScript (`app/static/js/` modules: `app.js`, `sidebar.js`, `column.js`, `custom_fields.js`, `kanban.js`) out of Jinja2 HTML templates.
- 🛡️ **Universal Double-Click Guard & Button Loading System:** Global event listeners in `app.js` (`submit` & `htmx:beforeRequest`) protecting all form submit buttons and standalone HTMX action buttons (`hx-post`, `hx-delete`, etc.) against duplicate clicks, with automated spinner injection and `data-loading="..."` state transitions.
- 📑 **Collapsible Sidebar Navigation:** "Trilho" logo, collapsible desktop sidebar (`w-4.5rem` icon mode with state persistence), off-canvas mobile drawer with hamburger toggle, board switching, "Pending Invitations" section, "Create New Board" modal, and active board member management.

---

## 🚀 Quick Start with `uv`

### 1. Prerequisites
- Python 3.12+ / 3.14 installed.
- MongoDB running locally on `mongodb://localhost:27017` (or remote Atlas connection string in `.env`).
- `uv` installed (`pip install uv` or `curl -LsSf https://astral.sh/uv/install.sh | sh`).

### 2. Environment Setup & Dependency Installation
```bash
# Clone the repository
git clone https://github.com/your-username/trilho_python.git
cd trilho_python

# Sync dependencies and create virtual environment using uv
uv sync
```

### 3. Seed & Clean MongoDB Database
```bash
# Clean database
uv run python -m tools.clean

# Seed database with test users & demo boards
uv run python -m tools.seed
```
*Creates default test user (`admin@trilho.com` / `password123`) and 3 demo Kanban boards.*

### 4. Docker & GCP Cloud Run Deployment
```bash
# Build Docker image locally
docker build -t trilho-app .

# Run Docker container locally using .env
docker run -d -p 8000:8000 --env-file .env trilho-app

# Deploy to GCP Cloud Run using interactive deployment script
uv run python -m tools.deploy_gcp
```

- **Web Interface:** Open `http://127.0.0.1:8000` in your browser.
- **Interactive Swagger API Docs:** Open `http://127.0.0.1:8000/docs` (development mode).

---

## 🧪 Running Tests
```bash
# Run unit & API integration tests
uv run pytest tests/test_api tests/test_web -v

# Run with test coverage
uv run pytest --cov=app --cov-report=term-missing
```

---

## 📚 Project Documentation
Detailed technical documentation is available under `docs/`:
- [`docs/01_ARCHITECTURE.md`](docs/01_ARCHITECTURE.md): System design, decoupled REST API, user invitations, canvas drag-to-scroll, and HTMX layer.
- [`docs/02_DATABASE.md`](docs/02_DATABASE.md): MongoDB schema specs, Beanie ODM documents, BoardInvitation model, and indexing.
- [`docs/03_AUTHENTICATION.md`](docs/03_AUTHENTICATION.md): Security implementation, JWT, secure cookies, and production hardening.
- [`docs/GETTING_STARTED.md`](docs/GETTING_STARTED.md): Step-by-step developer setup guide.
