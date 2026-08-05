# AGENTS.md - Trilho Project Memory & Context Configuration

This file serves as the primary context configuration for AI coding agents working on the **Trilho** codebase.

## 📌 Project Overview
**Trilho** is a modern Trello-like project management application built in Python with **FastAPI**, **MongoDB** (via Motor & Beanie ODM), **Jinja2 Templates**, **HTMX**, **Tailwind CSS**, **Lucide icons**, and **Sortable.js** for drag-and-drop interactivity.

## 🛠️ Stack & Standards
- **Runtime:** Python `3.14` / `3.12+` managed with **`uv`** (`pyproject.toml` + `uv.lock`)
- **Backend API:** FastAPI `^0.115.0` + Uvicorn `^0.34.0` (Decoupled REST API under `/api/v1/` + Swagger UI at `/docs`)
- **Database:** MongoDB `v7.0+` using Motor `^3.6.0` and Beanie ODM `^1.27.0`
- **Auth:** JWT (`PyJWT ^2.10.0`) + OAuth2 Password Bearer + `pwdlib[bcrypt] ^0.2.0`
- **Frontend Interactivity:** HTMX `^2.0.4` + Sortable.js `^1.15.6` + Tailwind CSS `^4.0.0`
- **Testing:** `pytest ^8.3.4`, `pytest-asyncio ^0.25.0`, `httpx ^0.28.1`, `pytest-playwright ^0.6.0`, `pytest-cov ^6.0.0`

## 📁 Repository Context Locations
- Architecture Documentation: `docs/01_ARCHITECTURE.md`
- Database Schema Documentation: `docs/02_DATABASE.md`
- Authentication Flow: `docs/03_AUTHENTICATION.md`
- Getting Started Guide: `docs/GETTING_STARTED.md`
- Memory Log: `docs/memory/CHANGELOG_MEMORY.md`
- System State: `docs/memory/PROJECT_STATE.md`
- Directives: `docs/memory/USER_DIRECTIVES.md`
- Token Usage Log: `docs/memory/TOKEN_USAGE.md`

## ⚠️ Important Rules for AI Agents
1. **Relative Pathing Only:** Never use hardcoded absolute file paths in documentation, code comments, or memory files (except local `.env`). Refer to files relatively (e.g., `'AGENTS.md'`, `'docs/memory/PROJECT_STATE.md'`).
2. **Main Branch Memory Rule:** Context files (`AGENTS.md`, `docs/memory/*`) should ONLY be updated/incremented when committing or merging on the `main` branch.
3. **Startup Context Loading:** Read all project memory context (`AGENTS.md`, `docs/memory/*`) at agent or chat session startup, holding it in session context.
4. **Mandatory Documentation & Memory Maintenance:** Automatically update `README.md`, `docs/` (`01_ARCHITECTURE.md`, `02_DATABASE.md`, etc.), and memory files (`docs/memory/CHANGELOG_MEMORY.md`, `docs/memory/PROJECT_STATE.md`, `docs/memory/USER_DIRECTIVES.md`) after ANY significant code, model, UI, or schema change—without waiting for explicit user prompts.
5. **Mandatory Comprehensive Testing Coverage:** Always implement all existing project test types (`tests/test_api/` REST integration tests and `tests/test_web/` Web UI HTMX tests) whenever introducing new features or making critical modifications to existing features.


