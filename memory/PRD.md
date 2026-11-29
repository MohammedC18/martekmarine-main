# PRD — Martek Marine Services Marketing Site

## Original Problem Statement
User asked: "Make an website" and uploaded the **Martek Marine E-Brochure — Service & Maintenance** PDF.

## Confirmed Requirements
- **Type:** Marketing / brochure site for Martek Marine Services LLP
- **Sections:** Home/hero, About, Services, Case Studies, Contact, Quote-request form
- **Design direction:** Bold/industrial + Clean corporate + Modern editorial (hybrid)
- **Auth:** Email + password (primary UI) + Emergent Google Sign-In (backend intact, UI hidden)
- **Email:** Resend transactional (iter 4) — quote notifications + acknowledgements + password reset
- **Content:** Extracted from the supplied PDF brochure

## User Personas
- Fleet manager / ship-owner procurement — sourcing OEM & aftermarket marine spares
- Vessel chief engineer — port-side service requests
- Marine technical superintendent — evaluating service partners
- Returning customer — signs in to track quote submissions + Martek replies

## Architecture
- **Frontend:** React 19 + TailwindCSS + Phosphor Icons. Routes: `/`, `/login`, `/signup`, `/forgot-password`, `/reset-password`, `/my-quotes`, `/auth/callback`.
- **Backend:** FastAPI + httpx (Emergent auth) + bcrypt (passwords) + Resend SDK (email).
- **Email flow:** Fire-and-forget via `asyncio.create_task` → `asyncio.to_thread(resend.Emails.send, …)` → never blocks/breaks API requests; failures are logged and swallowed.
- **Storage:** MongoDB — `quote_requests`, `contact_messages`, `status_checks`, `users`, `user_sessions`, `password_reset_tokens`, `login_attempts`.
- **Session:** 7-day httpOnly `session_token` cookie (path=/, secure, sameSite=none). Brute-force lockout uses `X-Forwarded-For`.

## API Surface (current)
Public
- `GET  /api/`
- `POST /api/quote` — creates the quote AND schedules 2 emails (Martek notification + customer ack)
- `POST /api/contact`

Auth (email/password)
- `POST /api/auth/signup`
- `POST /api/auth/login`
- `POST /api/auth/forgot-password` — enumeration-safe; schedules Resend reset email if user exists
- `POST /api/auth/reset-password`

Auth (Google OAuth via Emergent)
- `POST /api/auth/session`

Common
- `GET  /api/auth/me`
- `POST /api/auth/logout`

Auth-gated
- `GET  /api/quote` — admin PII list
- `GET  /api/quotes/me`
- `GET  /api/contact`
- `GET /api/status` / `POST /api/status`

## Implemented (log)
### 2026-01-27 — MVP
- Full marketing site (hero, about, services x6, case studies x3, quote, contact, footer)

### 2026-07-13 — Google Sign-In + My Quotes
- OAuth handshake, `/my-quotes` dashboard, session cookie model

### 2026-07-14 — Quote form UX
- Client-side guard + field-level error messages

### 2026-07-28 — Email + Password Auth
- Sign up, sign in, forgot, reset (bcrypt, brute-force lockout, X-Forwarded-For patched)

### 2026-08-02 — Resend Email Delivery
- **Quote submissions** → notification to `info@martekmarineservices.com` (Reply-To = customer) + acknowledgement to the customer
- **Password reset** → link email to the user
- **Graceful degradation:** if `RESEND_API_KEY` is missing OR Resend rejects (sandbox restriction, etc.), the failure is logged and the primary request still returns 201/200
- Branded HTML templates with `Archivo`-style headline weights, `#0B111A` ink, `#FF4F00` accent, table-based layout for wide email-client compatibility

## Test Status
- **44/45 backend tests pass** (10/10 email-specific + prior suites). One pre-existing xdist ordering flake in `test_auth_quotes.py::TestSeededAuth::test_quotes_me_empty_initially` — unrelated to email integration.
- Reports: `/app/test_reports/iteration_{1..4}.json`

## Known constraints (until user acts)
- **Resend is in sandbox mode.** With `RESEND_FROM_ADDRESS=onboarding@resend.dev`, Resend only delivers to the Resend account owner's email (`info@martekmarineservices.com`). Emails to any other address (customer acknowledgements, password-reset links to non-owner emails) are rejected with a 422 that our code logs cleanly. **To unlock delivery to any address**, verify a custom domain at `resend.com/domains` and update `RESEND_FROM_ADDRESS` to something like `notifications@martekmarineservices.com`.

## Prioritized Backlog
**P1**
- Verify `martekmarineservices.com` at resend.com/domains + switch `RESEND_FROM_ADDRESS` (unblocks customer acks + reset emails)
- Google Drive file storage (paused pending user's public-vs-moderated gallery answer)
- Admin dashboard (`role=admin`) to update quote `status` + `reply`

**P2**
- Per-IP throttling on `/api/auth/forgot-password` (Resend quota + Mongo storage guard)
- Password reset token TTL index (currently ISO string; code-side filter only)
- Detailed Services pages, downloadable brochures, SEO, multi-language

**P3**
- Split `App.js` into modules
- Reactivate Google Sign-In button on `/login`
- Sign-in link in main nav

## Next Tasks
1. (User) Verify Martek's domain in Resend → then update `RESEND_FROM_ADDRESS`
2. Resume Google Drive integration once user answers the gallery upload policy
3. Ship `/admin/quotes` dashboard (reuse existing session model, gate on `role=admin`)

## 2026-06 — Custom domain
- User wants martekmarineservices.com connected to the live site. Provided Emergent custom-domain steps (Auto-Link or manual DNS: A 162.159.142.117, A 172.66.2.113, CNAME www). Prereq: last deploy failed — needs successful redeploy first.
- Follow-up: APP_PUBLIC_URL (backend env, used in password-reset email links) must be https://martekmarineservices.com in production after domain is linked.
- Google Drive file storage: deferred by user.
- 2026-11-02: APP_PUBLIC_URL set to https://martekmarineservices.com (reset-email links). Preview URL itself cannot be renamed; custom domain must be linked via Deployments > Custom Domain.
