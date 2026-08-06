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

### 3. Modular Static Assets Architecture (`app/static/`)
All presentation styling and client-side JavaScript logic are strictly separated from Jinja2 templates into dedicated static assets mounted under `/static`:
- **CSS Stylesheet (`app/static/css/styles.css`):** Houses all custom styling, responsive sidebar collapse animations (`#main-sidebar.sidebar-contracted`), dark theme custom scrollbars, Sortable drag-and-drop ghost/drag visual feedback classes, and `.submitting` button glow pulse animations (`@keyframes btn-save-pulse`).
- **Client-Side JS Modules (`app/static/js/`):**
  - [`app.js`](file:///c:/Users/Danilo/code/trilho_python/app/static/js/app.js): Handles Lucide icon re-rendering, save status toast notifications (`showSaveStatus`), global HTMX lifecycle listeners (`htmx:afterSwap`, `htmx:beforeOnLoad`), and **Universal Double-Click Guard & Button Loading**:
    - Listens globally to `submit` and `htmx:beforeRequest` events to intercept all form submissions and standalone HTMX action buttons (`hx-post`, `hx-delete`, `hx-get`).
    - Prevents duplicate requests by setting `dataset.submitting = "true"` and disabling buttons immediately on click.
    - Inspects `data-loading="..."` attributes to inject animated SVG spinners and transition button text during server processing.
    - Resets button state and restores original HTML content upon request completion (`htmx:afterRequest` & `htmx:responseError`).
  - [`sidebar.js`](file:///c:/Users/Danilo/code/trilho_python/app/static/js/sidebar.js): Manages desktop sidebar contraction state with `localStorage` persistence (`sidebar_contracted`) and mobile off-canvas drawer toggle with backdrop overlay.
  - [`column.js`](file:///c:/Users/Danilo/code/trilho_python/app/static/js/column.js): Provides inline column title editing controls (`enableColumnTitleEdit`, `cancelColumnTitleEdit`) and tracks dragging state (`window.isColumnDragging`).
  - [`custom_fields.js`](file:///c:/Users/Danilo/code/trilho_python/app/static/js/custom_fields.js): Handles dynamic custom field modal options toggles (`toggleSelectOptions`) and choice input additions (`addSelectOptionInput`).
  - [`kanban.js`](file:///c:/Users/Danilo/code/trilho_python/app/static/js/kanban.js): Encapsulates **Sortable.js** horizontal column and vertical card drag-and-drop reordering with async `PATCH` REST API persistence, as well as drag-to-scroll canvas panning (`initDragToScroll`).
- **Clean HTML Templates (`app/templates/`):** All Jinja2 templates (`base.html`, `board/index.html`, `partials/custom_field_modal.html`) are 100% free of inline `<style>` and `<script>` tags, referencing external static assets cleanly.

### 4. Custom Field Management System
- **Board-Scoped Custom Field Library:** Custom fields are defined at the `Board` level (`board_id: Link[Board]`), restricting custom field definitions (`text`, `number`, `select`) strictly to the board they are created on.
- **Cross-Board Security Isolation:** Listing, creating, attaching, or detaching custom fields is restricted to accepted board members (`403 Forbidden` if unauthorized). Attaching a custom field definition from Board A to a card in Board B is rejected (`400 Bad Request`).
- **Default Fields & Automatic Card Attachment:** Board members can toggle custom fields as **Default** (`is_default`) and specify an optional **Default Value** (`default_value`). Newly created cards on the board automatically include all default custom fields pre-populated with default values.
- **Sidebar Management & Tags:** Active default fields are displayed in the board sidebar as UX-friendly tag pills showing field name, type badge, and default value preview, accompanied by a "Manage Default Fields" modal controller.
- **Dynamic Select Items:** When defining a `select` custom field, dynamic text inputs allow adding custom choice options (`options`).
- **Card Attachment & Modal Integration:** Cards display attached custom fields with type-appropriate controls (`<input type="text">`, `<input type="number">`, or `<select>`), saving values directly into `card.custom_fields`.


### 3. Board Invitation & Membership System
- **Owner Invitation Flow:** Board owner enters invitee email in the Board Settings Modal. The invitee is added with a `'pending'` status and displays email only.
- **Pending Invitations Sidebar:** Invited users see a dedicated "Pending Invitations" section in their sidebar listing boards with quick "Accept" and "Decline" actions.
- **Confirmation:** Upon accepting, the user is added to `board.member_ids`, and the board appears in their regular "Your Boards" list with full avatar & name display.
### 5. Password Recovery & Account Email Verification System
- **Email Verification Flow:** Newly registered users (`is_verified: False`) receive a 24-hour signed JWT activation link (`type: "email_verification"`, `sub: email`). Unverified accounts are blocked from authenticating (`403 Forbidden`) until activated via `/verify-email`. Includes a resend verification link workflow (`/resend-verification`).
- **PyJWT Password Reset Tokens:** Short-lived (15-minute) signed JWT tokens (`type: "password_reset"`, `sub: email`) generated via `create_password_reset_token` and validated by `decode_password_reset_token`.
- **Decoupled API & Web Controllers:** REST API endpoints (`/api/v1/auth/...`) and HTMX Web views (`/forgot-password`, `/reset-password`, `/verify-email`, `/resend-verification`).
- **Asynchronous Email Delivery & Development Fallback:** Reset and verification emails dispatched asynchronously via `BackgroundTasks` using Resend REST API or SMTP (`app/core/email.py`), with an automatic console output fallback in unconfigured dev/test environments.

### 4. Drag-and-Drop & Canvas Interactivity
- **Card & Column Ordering (Sortable.js):** 
  - **Card Drag-and-Drop:** Ordering within and across columns is handled client-side by **Sortable.js** for immediate optimistic UI updates, firing background async HTTP requests to `/api/v1/cards/{id}/move` to update the position index in MongoDB.
  - **Column Drag-and-Drop:** Horizontal column reordering uses **Sortable.js** with handle on `.column-header`, sending background requests to `/api/v1/columns/{id}/move` (`ColumnMove` schema) to re-index column positions across the board. A global `window.isColumnDragging` flag prevents triggering inline title editing while reordering.
- **Inline Column Title Editing:** Column headers support click-to-edit title forms (`enableColumnTitleEdit` & `cancelColumnTitleEdit`), submitting via `POST /columns/{id}/title`.
- **Drag-to-Scroll Canvas Panning:** Clicking and dragging on empty canvas space pans horizontal and vertical board views (`scrollLeft` / `scrollTop`) with `cursor-grab` visual feedback.
- **Flexible Vertical Column Layout:** Columns use `items-start`, `h-fit`, and `max-h-full` to scale vertically based on card count, with internal vertical scroll capping at viewport height.
