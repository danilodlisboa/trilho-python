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
Exposes standard RESTful JSON endpoints for authentication (`/auth`), boards (`/boards`), board invitations (`/boards/{id}/invitations`), columns (`/columns`), column drag-and-drop moves (`/columns/{id}/move`), cards (`/cards`), card drag-and-drop moves (`/cards/{id}/move`), sub-task checklists (`/cards/{id}/checklist`), and custom field definitions (`/custom-fields`). Endpoints generate interactive Swagger documentation at `/docs` in non-production environments.

### 2. Python Web UI (FastAPI + Jinja2 + HTMX)
Renders modern HTML views using Jinja2 templates. Uses **HTMX** for dynamic content swaps (real-time card filtering, inline column title editing, modal fetching, sub-task toggling, member removal, custom field creation/attachment/detachment) without requiring full page reloads or complex Node.js build pipelines.

### 3. Custom Field Management System
- **User-Scoped Custom Field Library:** Custom fields are defined at the `User` level (`user_id`), enabling any user to attach their custom fields (`text`, `number`, `select`) across any board they belong to or own.
- **Dynamic Select Items:** When defining a `select` custom field, dynamic text inputs allow adding custom choice options (`options`).
- **Card Attachment & Modal Integration:** Cards display attached custom fields with type-appropriate controls (`<input type="text">`, `<input type="number">`, or `<select>`), saving values directly into `card.custom_fields`.


### 3. Board Invitation & Membership System
- **Owner Invitation Flow:** Board owner enters invitee email in the Board Settings Modal. The invitee is added with a `'pending'` status and displays email only.
- **Pending Invitations Sidebar:** Invited users see a dedicated "Pending Invitations" section in their sidebar listing boards with quick "Accept" and "Decline" actions.
- **Confirmation:** Upon accepting, the user is added to `board.member_ids`, and the board appears in their regular "Your Boards" list with full avatar & name display.
- **Card Assignee Restriction:** Card assignees (`assignee_id`) are validated in both REST API and Web UI to ensure only accepted board members can be assigned tasks.

### 4. Drag-and-Drop & Canvas Interactivity
- **Card & Column Ordering (Sortable.js):** 
  - **Card Drag-and-Drop:** Ordering within and across columns is handled client-side by **Sortable.js** for immediate optimistic UI updates, firing background async HTTP requests to `/api/v1/cards/{id}/move` to update the position index in MongoDB.
  - **Column Drag-and-Drop:** Horizontal column reordering uses **Sortable.js** with handle on `.column-header`, sending background requests to `/api/v1/columns/{id}/move` (`ColumnMove` schema) to re-index column positions across the board. A global `window.isColumnDragging` flag prevents triggering inline title editing while reordering.
- **Inline Column Title Editing:** Column headers support click-to-edit title forms (`enableColumnTitleEdit` & `cancelColumnTitleEdit`), submitting via `POST /columns/{id}/title`.
- **Drag-to-Scroll Canvas Panning:** Clicking and dragging on empty canvas space pans horizontal and vertical board views (`scrollLeft` / `scrollTop`) with `cursor-grab` visual feedback.
- **Flexible Vertical Column Layout:** Columns use `items-start`, `h-fit`, and `max-h-full` to scale vertically based on card count, with internal vertical scroll capping at viewport height.
