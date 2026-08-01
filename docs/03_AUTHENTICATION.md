# 03 - Authentication & Security Specification

## Security Overview
**Trilho** uses standard **JWT (JSON Web Tokens)** with OAuth2 Password Bearer flow for the REST API and secure HTTP-only cookies for Web UI sessions.

### Password Hashing
Password hashes are salted and encrypted using **`pwdlib[bcrypt]`** (`PasswordHash.recommended()`), ensuring warning-free execution on Python 3.12, 3.13, and 3.14.

### Token Specification
- **Algorithm:** `HS256`
- **Expiration:** 24 Hours (Configurable via `ACCESS_TOKEN_EXPIRE_MINUTES`)
- **API Flow:** `Authorization: Bearer <JWT_TOKEN>` header
- **Web UI Flow:** `trilho_access_token` HTTP-Only, SameSite=Lax cookie

### Route Protection
Protected routes are guarded by FastAPI's dependency injection (`Depends(get_current_user)`). If an unauthenticated user attempts to access a protected API endpoint, a `401 Unauthorized` HTTP status is returned. If accessing web views (`/dashboard`, `/board/{id}`), the user is redirected to `/login`.
