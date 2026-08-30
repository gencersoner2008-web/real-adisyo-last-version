# Authentication Testing Playbook

This app uses a single shared password, not email/password accounts or JWT cookies.

## Current contract
- Login: `POST /api/auth/login` with `{ "password": "1234" }`
- Success: `{ "token": "real-coffee-session-token" }`
- Verify: `GET /api/auth/verify` with `Authorization: Bearer real-coffee-session-token`
- Password source: MongoDB `settings` document `_id: "app"`, field `app_password`; when absent, backend `.env` `APP_PASSWORD` is used
- Reset: authenticated `POST /api/auth/reset-password` unsets the database override and restores the env default

## Required checks
1. Read `/app/memory/test_credentials.md` before auth testing.
2. Confirm backend logs and supervisor status.
3. Test the documented password and capture the exact response status/detail.
4. If login fails, inspect whether MongoDB has a persisted `settings.app_password` override and compare it with `APP_PASSWORD`.
5. Verify successful login returns a token and `/api/auth/verify` accepts it.
6. Verify wrong passwords return HTTP 401 with a string detail and do not crash the frontend.

Do not migrate this app to email/password JWT authentication as part of this bug fix; preserve its existing single-password contract unless the user explicitly requests a new auth system.
