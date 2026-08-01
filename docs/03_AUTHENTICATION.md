# 03 - Authentication & Security Specification

## Security Overview
**Trilho** uses standard **JWT (JSON Web Tokens)** with OAuth2 Password Bearer flow for the REST API and secure HTTP-only cookies for Web UI sessions.

### Password Hashing
Password hashes are salted and encrypted using **`pwdlib[bcrypt]`** (`PasswordHash.recommended()`), ensuring warning-free execution on Python 3.12, 3.13, and 3.14.

### Token & Cookie Specification
- **Algorithm:** `HS256`
- **Expiration:** 24 Hours (Configurable via `ACCESS_TOKEN_EXPIRE_MINUTES`)
- **API Flow:** `Authorization: Bearer <JWT_TOKEN>` header
- **Web UI Flow:** `trilho_access_token` HTTP-Only, `SameSite=Lax`, `secure=_is_production` cookie
- **SECRET_KEY Enforcement:** Mandatory `SECRET_KEY` validation on startup; application refuses startup in production if `SECRET_KEY` is missing or empty.

### Route Protection
Protected routes are guarded by FastAPI's dependency injection (`Depends(get_current_user)`). If an unauthenticated user attempts to access a protected API endpoint, a `401 Unauthorized` HTTP status is returned. If accessing web views (`/dashboard`, `/board/{id}`), the user is redirected to `/login`.

### Production Security Hardening
- **CORS Middleware:** `CORSMiddleware` configured in [`app/main.py`](../app/main.py) to block unauthorized cross-origin requests in production.
- **Documentation Hardening:** Swagger UI (`/docs`) and ReDoc (`/redoc`) are automatically disabled when `ENVIRONMENT=production`.
- **Database Seed Endpoint Guard:** `/api/v1/seed` is conditionally excluded from application routes in production.
- **Container Hardening:** Execution via non-root user (`appuser:10001`) with Docker `HEALTHCHECK` probing `/login`.
