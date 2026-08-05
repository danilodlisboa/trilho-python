# PROJECT_STATE.md

Current architecture, active components, data models, and system status for **Trilho**.

## System Status
- **Status:** Active, security hardened, deployed to GCP Cloud Run, and verified with 23/23 passing tests.
- **Database:** MongoDB Atlas (`mongodb+srv://...`) via Motor async driver & Beanie ODM with `certifi` TLS CA configuration.
- **Framework:** FastAPI (`^0.115.0`) with Unified Web Controller Architecture (`app/web/`), Service Layer Pattern (`app/services/`), Jinja2 & HTMX presentation layer.
- **Security:** Strict production `SECRET_KEY` validation, secure cookies (`secure=_is_production`), `CORSMiddleware`, disabled `/docs` & `/redoc` in production, non-root Docker execution (`appuser:10001`), **Owner-Only Board Editing & Deletion Enforcement (`403 Forbidden`)**, **Confirmed Board Member Card Assignee Restrictions (`400 Bad Request`)**.
- **Features:** Unified Web Controller Architecture (`app/web/board.py`, `auth.py`), Service Layer Pattern (`app/services/board_service.py`, `card_service.py`, `custom_field_service.py`, `auth_service.py`), Account Email Verification System (24-hour JWT activation link, unverified login blocking `403 Forbidden`, resend link workflow), PyJWT Password Recovery System via Email (15-min JWT reset tokens, Resend API / SMTP email delivery, console log fallback), Default Custom Fields Management & Auto-Attachment System (`is_default`, `default_value`, sidebar tag badges & modal management), Board-Scoped Custom Field Management System (`board_id`, cross-board security isolation), Canvas & Column Scroll Position Preservation across HTMX swaps (`app/static/js/kanban.js`), Modular Static Assets Architecture (CSS/JS Separation under `app/static/`), Sortable.js card & column drag-and-drop reordering (`POST /board/columns/{id}/move` & `POST /board/cards/{id}/move`), inline column title editing, Collapsible Desktop Sidebar (`w-4.5rem`) & Mobile Drawer, Drag-to-Scroll Canvas Panning, Flexible Vertical Column Heights, Board User Invitations System (pending tags, sidebar pending invitations list, accept/decline flows, member removal), real-time HTMX filtering, card detail modal with datetime picker (`<input type="datetime-local">`), automatic documentation & memory maintenance enforcement.

## Active Data Models (MongoDB / Beanie ODM)
- `User`: User accounts, emails, bcrypt password hashes (`pwdlib`), avatar URLs, `is_verified: bool = False`.
- `Board`: User-owned and shared Kanban boards, storing `owner_id: Link[User]`, `member_ids: List[Link[User]]`, and `invitations: List[BoardInvitation]`.
- `BoardInvitation`: Embedded invitation model (`id`, `email`, `status`, `invited_by`, `created_at`).
- `Column`: Dynamic columns per board ("To Do", "In Progress", "In Review", "Done").
- `Card`: Draggable cards with priority tags, due dates/times (`Optional[datetime]`), assignees (restricted strictly to accepted board members), sub-task checklists, custom field values (`custom_fields`), and position ordering.
- `CustomFieldDefinition`: Board-scoped custom field metadata (`board_id`, `name`, `field_type`, `options`, `is_default`, `default_value`, `created_at`).


