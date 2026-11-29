# Auth Testing Playbook — Martek Marine (Email + Password + Existing Google)

## Overview
Two auth mechanisms co-exist and share the SAME `users` + `user_sessions` collections:
1. **Emergent Google OAuth** (from `/login/google` — currently hidden from the UI but the backend endpoint `POST /api/auth/session` remains).
2. **Email + password** (new — `POST /api/auth/signup`, `POST /api/auth/login`, `POST /api/auth/forgot-password`, `POST /api/auth/reset-password`).

Both flows set the same `session_token` httpOnly cookie (7-day TTL) and both work with `GET /api/auth/me`, `POST /api/auth/logout`, and `GET /api/quotes/me`.

## MongoDB Collections
- `users` — `user_id` (UUID), `email` (unique index), `name`, `picture`, `password_hash` (nullable — Google-only users have it null), `created_at`
- `user_sessions` — `session_token`, `user_id`, `expires_at`, `created_at`
- `password_reset_tokens` — `token`, `user_id`, `email`, `expires_at` (TTL index — auto-clean), `used_at` (null until used)
- `login_attempts` — `identifier` (`ip:email`), `count`, `lockout_until`

## Backend Endpoints

### POST /api/auth/signup
Body: `{"email": "...", "password": "min-8-chars", "name": "optional"}`
Behaviour:
- If no user with that email → create new user + password_hash, auto-login (set cookie), return `{user, session_token}`
- If user exists AND has a password_hash → 409 "Email already registered — please sign in"
- If user exists but has NO password_hash (Google-only) → **attach** the password to the existing user_id (single canonical identity), auto-login

### POST /api/auth/login
Body: `{"email": "...", "password": "..."}`
- Brute-force protected: 5 failed attempts / 15-min lockout per `ip:email`
- Success → sets session_token cookie, returns `{user, session_token}`
- Failure → 401 (or 429 if locked out)

### POST /api/auth/forgot-password
Body: `{"email": "..."}`
- **Always returns 200** (no user enumeration)
- If user exists → generates a `secrets.token_urlsafe(48)` token, stores in `password_reset_tokens` with 30-min expiry
- Since email delivery is deferred, the reset link is **logged to backend stdout** AND surfaced in the response for admin dev-mode only (`X-Debug-Reset-Link` header) if a special dev flag is set

### POST /api/auth/reset-password
Body: `{"token": "...", "password": "new-min-8-chars"}`
- Looks up token, checks not expired, not used
- Updates password_hash on the user, marks token as used

## Seeded Admin (for testing)
Env-driven. If `ADMIN_EMAIL` + `ADMIN_PASSWORD` are set in `.env`, an admin user is created/refreshed on backend startup.

## Manual Testing

### Signup + Login
```
API=$(grep REACT_APP_BACKEND_URL /app/frontend/.env | cut -d= -f2)
curl -s -X POST $API/api/auth/signup -H "Content-Type: application/json" \
  -d '{"email":"qa1@example.com","password":"secret1234","name":"QA One"}'

curl -s -X POST $API/api/auth/login -H "Content-Type: application/json" \
  -c /tmp/c.txt -d '{"email":"qa1@example.com","password":"secret1234"}'

curl -s -b /tmp/c.txt $API/api/auth/me
```

### Forgot / Reset
```
curl -s -X POST $API/api/auth/forgot-password -H "Content-Type: application/json" \
  -d '{"email":"qa1@example.com"}'
# Check backend logs for the reset link
mongosh mongodb://localhost:27017/test_database --quiet --eval \
  'db.password_reset_tokens.find({email:"qa1@example.com"}).sort({expires_at:-1}).limit(1).forEach(printjson)'

curl -s -X POST $API/api/auth/reset-password -H "Content-Type: application/json" \
  -d '{"token":"<paste>","password":"newpass1234"}'
```

### Brute-force lockout
Send 6 wrong passwords for the same email — the 6th should return 429.

### Frontend Playwright
- Set `session_token` cookie (from login response) with `httpOnly:true, secure:true, sameSite:"None", path:"/"` to test `/my-quotes` in an authed state.

## Clean-up
```
mongosh mongodb://localhost:27017/test_database --quiet --eval '
db.users.deleteMany({email:/^qa\d+@example\.com/});
db.user_sessions.deleteMany({});
db.password_reset_tokens.deleteMany({});
db.login_attempts.deleteMany({});
print("cleaned");
'
```
