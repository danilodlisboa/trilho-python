# Project Specification: Trilho (Pure Python, FastAPI & MongoDB Stack)

Create a Trello-like project management application named **"Trilho"** built in **Python** using **FastAPI**, **Jinja2 Templates**, **HTMX**, **Tailwind CSS**, **Lucide icons**, and **Sortable.js** for drag-and-drop interactivity, backed exclusively by **MongoDB**. The backend must function as a decoupled REST API (`/api/v1/...`) to serve web, mobile, or third-party apps.

---

## 🛠️ REQUIRED TECH STACK (STABLE & ACTIVELY MAINTAINED VERSIONS)
- **Runtime & Package/Environment Manager:** Python `3.14` / `3.12+` with **`uv`** (Astral's lightning-fast, modern Python virtual environment & lockfile manager using `pyproject.toml` & `uv.lock`)
- **Backend Framework:** FastAPI `^0.115.0` (ASGI Web Framework) + Uvicorn `^0.34.0` (ASGI Server)
- **Data Validation & Schemas:** Pydantic `^2.10.0` (Native FastAPI schema engine)
- **Database & ODM:** MongoDB `v7.0+` with **Motor** `^3.6.0` (Official MongoDB async driver) & **Beanie ODM** `^1.27.0` (Actively maintained Pydantic-based async ODM)
- **Authentication & Security:** JWT with **`PyJWT ^2.10.0`**, `OAuth2PasswordBearer`, and password hashing via **`pwdlib[bcrypt] ^0.2.0`** / `bcrypt ^4.2.0`
- **Template Engine:** Jinja2 `^3.1.5`
- **Interactivity & State:** HTMX `^2.0.4` (for dynamic page swaps, filters, and modal loading without page reloads)
- **Drag & Drop:** Sortable.js `^1.15.6` (integrated via HTMX / REST API with immediate optimistic UI updates)
- **Styling & UI:** Tailwind CSS `^4.0.0` (Dark Mode default) + Lucide icons `lucide ^0.469.0`
- **Testing Suite:**
  - `pytest ^8.3.4` (Test runner)
  - `pytest-asyncio ^0.25.0` (Async test support)
  - `httpx ^0.28.1` (FastAPI async test client)
  - `trilho_test_db` / `testcontainers ^4.9.0` (Isolated MongoDB test instance)
  - `pytest-playwright ^0.6.0` (End-to-end headless browser testing)
  - `pytest-cov ^6.0.0` (Test coverage reporting)

---

## 1. AUTHENTICATION AND USERS
- **Login and Register Screens (`/login` and `/register`):**
  - Registration with Name, Email, and Password (salted password hash with `pwdlib/bcrypt`).
  - User login generating JWT session.
- **Route Protection:**
  - FastAPI middleware / dependencies (`Depends(get_current_user)`) blocking unauthenticated access to `/board` and `/dashboard`.
- **User Header:**
  - Display photo/avatar, name, and email of the authenticated user.
  - **Sign Out** button.

---

## 2. NO-SQL DATABASE MODEL (MongoDB Schemas via Beanie ODM)
- **`User` Collection:** `_id`, `name`, `email`, `passwordHash`, `avatarUrl`, `createdAt`.
- **`Board` Collection:** `_id`, `title`, `description`, `ownerId` (ref User), `members` (Array of User IDs), `createdAt`.
- **`Column` Collection:** `_id`, `boardId`, `title`, `order` (Number), `createdAt`.
- **`Card` Collection:** `_id`, `columnId`, `boardId`, `title`, `description`, `priority` ("high" | "medium" | "low"), `dueDate` (Date), `assigneeId` (ref User), `checklist` (Array: `{ id, text, completed }`), `order` (Number), `createdAt`.

---

## 3. DECOUPLED REST API (FOR EXTERNAL & MOBILE APPS)
- Decoupled RESTful API endpoints (`/api/v1/...`) providing JSON endpoints for external clients (Mobile, Web, CLI):
  - `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `GET /api/v1/auth/me`
  - `GET/POST /api/v1/boards`, `GET/PUT/DELETE /api/v1/boards/{id}`
  - `POST /api/v1/columns`, `PUT/DELETE /api/v1/columns/{id}`
  - `POST /api/v1/cards`, `PUT/DELETE /api/v1/cards/{id}`, `PATCH /api/v1/cards/{id}/move`
  - `POST/PATCH/DELETE /api/v1/cards/{id}/checklist`
  - `POST /api/v1/seed`

---

## 4. MAIN KANBAN BOARD
- 4 default columns when creating a board: "To Do", "In Progress", "In Review", "Done".
- Create, rename, and delete columns via API / HTMX.
- **Draggable Cards (Drag-and-Drop):**
  - Move cards between columns and reorder within the same column.
  - **Optimistic Updates:** Immediate visual update in the UI via Sortable.js while synchronizing via API with MongoDB.
- Each card displays: title, short description, priority visual badge (High=red, Medium=yellow, Low=green), assignee avatar, and due date (highlighted red if overdue).
- Card counter per column and quick card creation trigger.

---

## 5. CARD DETAIL MODAL
- Dynamic HTML modal loaded via HTMX (`/cards/{id}/modal`).
- Inline card title editing.
- Detailed description text field.
- Dynamic priority and due date updates.
- **Interactive Checklist:** Add sub-tasks, toggle completed state with visual progress bar (ex: "2/5 completed").
- Assignee selection (assign to a team member).
- Card deletion with confirmation dialog.

---

## 6. SIDEBAR AND NAVIGATION
- "Trilho" logo.
- List of user-owned and member boards retrieved from MongoDB.
- Instant switching between boards.
- "Create New Board" button.
- List of team members assigned to the active board.

---

## 7. HEADER AND FILTERS
- Editable board name.
- Real-time search field (filters cards by title or description).
- Priority filter (High/Medium/Low) and Assignee filter.
- Dark/Light mode toggle (Dark Mode default).

---

## 8. INITIAL DEMO DATABASE (SEED DATA)
- Seed route/script (`python -m app.seed` or `uv run python -m app.seed`) to populate MongoDB with:
  - 1 Test User (`admin@trilho.com` / `password123`).
  - 3 Boards with cards distributed across columns.
  - Diverse members, due dates, and sub-task checklists.

---

## 9. DESIGN & UX
- Dark mode default with modern sleek visual palette.
- Responsive layout (horizontal scroll for columns on mobile).
- Smooth drag-and-drop animations and modal transitions.
- Visual save status indicator ("Saving...", "Saved to DB").

---

## 10. TESTING STRATEGY (BACKEND & FRONTEND)
- **Backend API & Unit Tests (`pytest` + `pytest-asyncio` + `httpx`):**
  - Isolated database testing using test DB (`trilho_test_db`) or `testcontainers[mongodb]`.
  - Authentication flow tests (Register, Login, JWT verification, Invalid credentials, Protected route access).
  - REST API endpoint integration tests (`/api/v1/boards`, `/api/v1/columns`, `/api/v1/cards`, `/api/v1/cards/{id}/move`, checklist operations).
- **Web Interface & HTMX Fragment Tests (`pytest` + `httpx`):**
  - Tests verifying HTMX partial HTML responses for card modal loading, checklist toggling, and real-time board search swaps.
- **Frontend End-to-End (E2E) Browser Tests (`pytest-playwright`):**
  - Automated browser testing verifying end-to-end user workflows: login page interaction, drag-and-drop card movement between columns, modal editing, and dark mode toggling.
- **Test Coverage Reporting (`pytest-cov`):**
  - One-command test execution via `uv run pytest` with coverage report generation.

---

## 11. STANDARD PROJECT DOCUMENTATION
Upon completing the implementation, create the standard project documentation:
- `README.md`: Overview, quick start, tech stack, features, and running instructions.
- `docs/` Directory Structure:
  - `docs/01_ARCHITECTURE.md`: Technical design, system layers, FastAPI + Jinja2 + HTMX architecture, and API decoupling.
  - `docs/02_DATABASE.md`: MongoDB schema details, collections (`User`, `Board`, `Column`, `Card`), Beanie ODM setup, and indexing.
  - `docs/03_AUTHENTICATION.md`: JWT auth flow, OAuth2 Password Bearer implementation, cookie management, and security.
  - Additional topic documentation files as needed for full clarity (e.g. `docs/04_REST_API.md`, `docs/05_TESTING.md`).
  - `docs/GETTING_STARTED.md`: Environment setup with `uv`, dependencies, running MongoDB, executing seed scripts, and launching dev server.

---

## 12. AGENT MEMORY & PROJECT CONTEXT PERSISTENCE (`AGENTS.md` & `docs/memory`)
- **Memory & Context Model:** Create a complete project memory file model for the current project (e.g. root `AGENTS.md` and structured context files under `docs/memory/`).
- **Agent Standard Compatibility:** Store full project context in standard formats accepted by Antigravity, Claude, and other AI coding agents.
- **Startup Context Loading:** Read all project context (`AGENTS.md`, `docs/memory/*`) **only when starting the agent or chat session**, and hold it in the session memory for optimized usage during execution.
- **Commit History Integration:** Read, analyze, and incorporate git commit history into the memory context.
- **Main Branch Memory Increment Rule:** Memory context files (`AGENTS.md`, `docs/memory/*`) must **ONLY** be updated / incremented when committing or merging on the `main` branch.
- **Documentation Maintenance:** Automatically update `README.md` and `docs/` documentation files after any significant agent commit or architectural change, if necessary.
- **Directory Structure (`docs/memory/`):**
  - `docs/memory/CHANGELOG_MEMORY.md`: Chronological log of major technical milestones, features, and context changes.
  - `docs/memory/PROJECT_STATE.md`: Current architecture, active components, data models, and system status.
  - `docs/memory/USER_DIRECTIVES.md`: Explicit user preferences, coding guidelines, architectural constraints, and instructions.
- **General Pathing Rule:** **NEVER** use hardcoded or mocked absolute file paths in documentation and memory files (with the exception of local `.env`). For root files like `AGENTS.md`, always use relative reference `'AGENTS.md'`, and relative paths like `'docs/memory/PROJECT_STATE.md'`.
