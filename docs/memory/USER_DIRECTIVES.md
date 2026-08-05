# USER_DIRECTIVES.md

Explicit user directives, architectural preferences, and instructions for **Trilho**.

## Directives
1. **Pure Python Preference:** Use Python as the primary ecosystem without unnecessary multi-stack complexity or Node.js build steps.
2. **Decoupled Backend REST API:** Maintain a clean, documented JSON REST API (`/api/v1/...`) with OpenAPI/Swagger docs (`/docs`) capable of serving mobile and third-party apps alongside the web UI.
3. **Single Database Engine:** Use strictly **MongoDB** (via Motor & Beanie ODM). No secondary SQL or caching databases.
4. **Optimistic Drag-and-Drop:** Use Sortable.js + HTMX for instant optimistic UI updates on card move operations.
5. **Pathing Constraints:** Never hardcode absolute filesystem paths in docs or memory files (except local `.env`). Refer to paths relatively (e.g. `'AGENTS.md'`).
6. **Main Branch Memory Increments:** Update `AGENTS.md` and `docs/memory/*` only on the `main` branch.
7. **Python 3.14 Compatibility:** Ensure all libraries (`pwdlib`, `PyJWT`, `Beanie`, `Pydantic v2`) run warning-free on Python 3.14.
8. **Automatic Documentation & Memory Maintenance:** Every significant code change, UI control enhancement, model update, or architectural tweak MUST automatically be documented in project docs (`README.md`, `docs/*`) and memory logs (`docs/memory/CHANGELOG_MEMORY.md`, `docs/memory/PROJECT_STATE.md`, `docs/memory/USER_DIRECTIVES.md`).
9. **Mandatory Comprehensive Test Implementation:** Whenever implementing new features or making critical feature modifications, AI agents MUST write and execute all existing project test suite types (`tests/test_api/` REST integration tests and `tests/test_web/` Web UI HTMX tests).


