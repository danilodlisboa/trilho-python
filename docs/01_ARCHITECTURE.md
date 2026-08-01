# 01 - System Architecture & Design

**Trilho** is designed as a decoupled Python application using **FastAPI** for both the backend REST API layer and the server-side Jinja2/HTMX presentation layer.

## Architecture Layers

```
                                +---------------------------+
                                |  Web Browser / Mobile App |
                                +-------------+-------------+
                                              |
                       +----------------------+----------------------+
                       | HTTP Requests (JSON API or HTMX Swaps)    |
                       v                                             v
        +------------------------------+             +------------------------------+
        | Decoupled REST API (/api/v1) |             | Web UI Controller (/board)   |
        +--------------+---------------+             +--------------+---------------+
                       |                                            |
                       +----------------------+----------------------+
                                              | Pydantic Schemas
                                              v
                               +------------------------------+
                               | Beanie ODM & Motor Driver    |
                               +--------------+---------------+
                                              |
                                              v
                               +------------------------------+
                               |       MongoDB Engine         |
                               +------------------------------+
```

### 1. Decoupled REST API (`/api/v1/...`)
Exposes standard RESTful JSON endpoints for authentication (`/auth`), boards (`/boards`), columns (`/columns`), cards (`/cards`), card drag-and-drop moves (`/cards/{id}/move`), and sub-task checklists (`/cards/{id}/checklist`). Endpoints generate interactive Swagger documentation at `/docs` in non-production environments.

### 2. Python Web UI (FastAPI + Jinja2 + HTMX)
Renders modern HTML views using Jinja2 templates. Uses **HTMX** for dynamic content swaps (real-time card filtering, modal fetching, sub-task toggling) without requiring full page reloads or complex Node.js build pipelines.

### 3. Drag-and-Drop & Canvas Interactivity
- **Card Ordering (Sortable.js + HTMX):** Card ordering within and across columns is handled client-side by **Sortable.js** for immediate optimistic UI updates, which then fires background asynchronous HTTP requests to `/api/v1/cards/{id}/move` to update the position index in MongoDB.
- **Drag-to-Scroll Canvas Panning:** Clicking and dragging on empty canvas space pans horizontal and vertical board views (`scrollLeft` / `scrollTop`) with `cursor-grab` visual feedback.
- **Flexible Vertical Column Layout:** Columns use `items-start`, `h-fit`, and `max-h-full` to scale vertically based on card count, with internal vertical scroll capping at viewport height.
