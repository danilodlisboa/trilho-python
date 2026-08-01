# PROJECT_STATE.md

Current architecture, active components, data models, and system status for **Trilho**.

## System Status
- **Status:** Active, security hardened, deployed to GCP Cloud Run, and verified with 13/13 passing tests.
- **Database:** MongoDB Atlas (`mongodb+srv://...`) via Motor async driver & Beanie ODM with `certifi` TLS CA configuration.
- **Framework:** FastAPI (`^0.115.0`) with Jinja2 & HTMX presentation layer.
- **Security:** Strict production `SECRET_KEY` validation, secure cookies (`secure=_is_production`), `CORSMiddleware`, disabled `/docs` & `/redoc` in production, non-root Docker execution (`appuser:10001`).
- **UX Features:** Sortable.js drag-and-drop, Drag-to-Scroll Canvas Panning, Flexible Vertical Column Heights, real-time HTMX filtering, card detail modal.

## Active Data Models (MongoDB / Beanie ODM)
- `User`: User accounts, emails, bcrypt password hashes (`pwdlib`), avatar URLs.
- `Board`: User-owned and shared Kanban boards.
- `Column`: Dynamic columns per board ("To Do", "In Progress", "In Review", "Done").
- `Card`: Draggable cards with priority tags, due dates, assignees, sub-task checklists, and position ordering.
