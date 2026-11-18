# Deployment guide

Three pieces go online: the **database** (Supabase), the **backend** (a container) and the
**frontend** (static files). Menu names in hosting dashboards change often: follow the idea,
not the exact click path.

## 0. Before you start

- [ ] `cd backend && uv run pytest` passes
- [ ] `docs/security-checklist.md` completed
- [ ] `docker build -t enterprise-api backend` works on your computer
- [ ] No `.env` in Git (`git ls-files | grep -E '(^|/)\.env$'` prints nothing)

## 1. Database (Supabase)

You may reuse your project or create a separate one for production (recommended for real data).

1. SQL Editor: run `backend/migrations/001` to `008` **in order**.
2. Run `sql_tests/security_audit.sql`: the last row must say `0 problema(s) encontrado(s)`.
3. Create your first admin (see README, "First admin").
4. Collect: Project URL, publishable key (frontend), secret key (backend only).

## 2. Backend (container)

Any host that runs a Docker image works. Build context and Dockerfile: the `backend/` folder.

Environment variables of the service (never in Git, never in the image):

| Variable | Value |
|---|---|
| `ENVIRONMENT` | `production` (already the image default) |
| `SUPABASE_URL` | `https://<project-ref>.supabase.co` |
| `SUPABASE_SECRET_KEY` | the secret key |
| `CORS_ORIGINS` | your frontend address, e.g. `https://app.example.com` |

Health check path: `/api/health`. The service must listen on the `PORT` the host provides
(the image already reads it). If the service refuses to start, its log says which setting is unsafe.

Free plans often put the service to sleep when idle: the first request afterwards is slow.

## 3. Frontend (static host)

1. Publish the `frontend/` folder (no build step). Netlify and Cloudflare Pages also read `_headers`.
2. In `frontend/assets/js/config.js` set the real address in `API_BASE_URL` (production branch).
3. Redeploy. Open the site: the login page must load without console errors.

## 4. Connect them

- **Backend:** `CORS_ORIGINS` = the exact frontend address (scheme and host, no trailing slash).
- **Supabase, Authentication, URL configuration:** Site URL = the frontend address; add it to the
  redirect URLs. Remove `localhost` entries you no longer need.

## 5. Smoke test (10 minutes)

1. `https://<api>/api/health` returns `{"status":"ok", ...}`; `https://<api>/docs` returns 404.
2. Register a new user: the dashboard says an admin must assign a role.
3. As admin, open Users and assign `manager`.
4. As that manager: create a customer and a product with stock, create an order,
   check the dashboard and Indicators, cancel the order, check stock came back.
5. With the publishable key, `POST /rest/v1/rpc/create_order` must fail (see the checklist).

## 6. Optional: email confirmation with your own SMTP

Off by default: users enter right after registering. Before a public launch consider turning it on:

1. Supabase, Authentication, SMTP settings: configure a real mail provider (the built-in mail
   sender is meant for tests and is heavily limited).
2. Authentication, Providers, Email: enable "Confirm email".
3. **Adapt the registration page.** With confirmation on, `signUp` returns a user but **no session**:
   the page must say "Check your email to confirm your account" instead of going to the dashboard,
   and login must handle "email not confirmed". Do this and test it before enabling the setting.

## 7. Updating

- Backend: redeploy the image. If the change needs a migration, run it **before** deploying.
- Frontend: redeploy the static files.
- Migrations are never edited after being applied: a change is a new numbered file.
- Rotating a leaked key: create a new secret key in Supabase, update the service variable,
  redeploy, then revoke the old key.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| Service restarts at once | Unsafe or missing production setting (read the log) |
| Browser: CORS error | `CORS_ORIGINS` does not match the frontend address exactly |
| 401 on every request | Frontend and backend use different Supabase projects |
| 503 on orders, BI or dashboard | A migration was not run in this Supabase project |
| Scripts blocked in the browser | A wrong `integrity` hash on a CDN script |
