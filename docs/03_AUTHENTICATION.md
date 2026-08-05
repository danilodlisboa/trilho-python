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

### Account Email Verification System
- **Default Unverified State:** Newly registered accounts (`is_verified=False`) are blocked from authenticating (`403 Forbidden` on login page alert banner).
- **24-Hour Signed Verification Tokens:** `create_email_verification_token` generates a 24-hour signed JWT token (`type: "email_verification"`, `sub: <email>`).
- **Activation Endpoints & Views:** Web UI activation via `GET /verify-email?token=...`.
- **Resend Verification Flow:** Web UI `/resend-verification` allows requesting a new activation link.

### Password Recovery & Email System
- **Signed Reset Tokens:** `create_password_reset_token` generates a 15-minute signed JWT token containing `type: "password_reset"` and `sub: <email>`.
- **Web UI Routes:** Password recovery views via `/forgot-password` & `/reset-password`.
- **Resend REST API & SMTP Support:** Sends emails via Resend API (`RESEND_API_KEY`) or standard SMTP (`smtp.resend.com` / `SMTP_SERVER`).
- **Sender Identity & Testing Domain:**
  - For testing without a custom domain, set `SMTP_FROM_EMAIL=onboarding@resend.dev` (delivers only to the email registered on your Resend account).
  - For production, add and verify your custom domain on [resend.com/domains](https://resend.com/domains) and set `SMTP_FROM_EMAIL=noreply@yourdomain.com`.
- **Local Console Fallback:** Unconfigured development/test environments automatically log reset links to server `stdout` for offline testing.

### Production Security Hardening
- **CORS Middleware:** `CORSMiddleware` configured in [`app/main.py`](../app/main.py) to block unauthorized cross-origin requests in production.
- **Documentation Hardening:** Swagger UI (`/docs`) and ReDoc (`/redoc`) are automatically disabled when `ENVIRONMENT=production`.
- **Container Hardening:** Execution via non-root user (`appuser:10001`) with Docker `HEALTHCHECK` probing `/login`.
