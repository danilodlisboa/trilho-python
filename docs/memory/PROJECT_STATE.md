# PROJECT_STATE.md

Current architecture, active components, data models, and system status for **Trilho**.

## System Status
- **Status:** Initializing project structure and core application modules.
- **Database:** MongoDB (`mongodb://localhost:27017/trilho_db`).
- **Framework:** FastAPI with Jinja2 & HTMX.

## Active Data Models (MongoDB / Beanie ODM)
- `User`: User accounts, emails, password hashes, avatar URLs.
- `Board`: User-owned and shared Kanban boards.
- `Column`: Dynamic columns per board ("To Do", "In Progress", "In Review", "Done").
- `Card`: Draggable cards with priority tags, due dates, assignees, sub-task checklists, and position ordering.
