# Enterprise System

An educational web application that integrates **ERP** (products, inventory, orders),
**CRM** (customers) and **BI** (indicators from real data) for a generic product store.
Built step by step, with security and tests at every stage.

## Features

| Module | What it does | Who can use it |
|---|---|---|
| **Accounts** | Self-registration, login, logout. New users start as `pending` | everyone |
| **Admin** | List users and assign roles | `admin` |
| **CRM** | Customers: create, search, edit, delete, link to their orders | `seller`, `manager`, `admin` |
| **ERP: products** | Catalog, stock, minimum stock, activate/deactivate, audited stock adjustments | view: ERP roles; edit: `products:write` |
| **ERP: orders** | Orders with automatic stock decrease, price snapshot, cancellation that restores stock | view: ERP roles; create/cancel: see permissions |
| **BI** | Sales per day, top products, top customers, low stock, period comparison | `manager`, `admin` |
| **Dashboard** | Real numbers per role and one navigation bar | everyone signed in |

## Architecture

```text
 Browser (HTML/CSS/JS, ES modules)
   │  sign up / sign in                       │  business requests + access token
   ▼                                          ▼
 Supabase Auth  ──── access token ───►  FastAPI backend  ──(secret key)──►  Supabase Postgres
 (publishable key only)                 validates the token (JWKS),          tables are closed to the
                                        reads the role from `profiles`,      browser (RLS, no grants);
                                        checks module/permission,            business rules run in
                                        validates input (Pydantic)           database functions
```

Key rules: the browser never receives the secret key; roles are always read from the database
(never from the token); the browser can reach only `profiles` (its own row, read-only).

## Tech stack

- **Frontend:** HTML5, CSS3, JavaScript ES modules, [Motion](https://motion.dev) (CDN), supabase-js (CDN), [Biome](https://biomejs.dev) (formatting and linting)
- **Backend:** Python 3.13, FastAPI, Uvicorn, Pydantic, PyJWT, managed with `uv`
- **Database and auth:** Supabase (PostgreSQL, Auth)
- **Documentation:** [MkDocs](https://www.mkdocs.org) with the Material theme

## Project structure

```text
enterprise-system/
├── README.md
├── mkdocs.yml               MkDocs configuration
├── docs/                    documentation pages (Markdown)
├── backend/
│   ├── Dockerfile  .dockerignore  .env.example  pyproject.toml  uv.lock
│   ├── migrations/          001 ... 008, applied by hand in the Supabase SQL Editor
│   ├── sql_tests/           database tests and the security audit (run in the SQL Editor)
│   ├── app/
│   │   ├── main.py          app factory: CORS, security headers, routers
│   │   ├── core/            settings and token verification
│   │   ├── db/              Supabase admin client
│   │   ├── api/             deps.py (auth) and routes/
│   │   ├── services/        authorization.py (roles, modules, permissions)
│   │   ├── repositories/    database access, one file per area
│   │   └── schemas/         Pydantic models (input validation and output shape)
│   └── tests/               pytest suite
└── frontend/
    ├── index.html  _headers
    ├── pages/               dashboard, crm, erp, orders, bi, admin, register
    └── assets/
        ├── css/
        └── js/              config.js, nav.js, ui.js, theme.js, motion.js,
                             services/ (API calls), components/ (drawing), pages/ (logic)
```

## Getting started

Requirements: Python 3.13+, [uv](https://docs.astral.sh/uv/), Git, a Supabase project.

1. **Supabase.** Create a project. In the SQL Editor, run every file in `backend/migrations/`
   **in order** (001 to 008). Saving the file is not enough: it must be executed.
2. **Backend settings.** `cp backend/.env.example backend/.env` and fill `SUPABASE_URL` and
   `SUPABASE_SECRET_KEY`. Never commit `.env`.
3. **Frontend settings.** In `frontend/assets/js/config.js` set the Supabase URL and the
   **publishable** key (public by design) and check `API_BASE_URL`.
4. **Run.**
   ```bash
   cd backend && uv sync && uv run uvicorn app.main:app --reload --port 8000
   cd frontend && python3 -m http.server 5500      # in another terminal
   ```
   Open http://localhost:5500.
5. **First admin.** Register an account, then in the SQL Editor:
   ```sql
   update public.profiles set role = 'admin'
    where id = (select id from auth.users where email = 'you@example.com');
   ```
   From then on, assign roles from the Users page.

## Configuration

| Variable | Where | Meaning |
|---|---|---|
| `ENVIRONMENT` | backend | `development` (default) or `production` |
| `CORS_ORIGINS` | backend | Comma-separated frontend addresses. In production: `https://` only, no `*` |
| `SUPABASE_URL` | backend | `https://<project-ref>.supabase.co` (required in production) |
| `SUPABASE_SECRET_KEY` | backend | Secret key. Backend only. Required in production |
| `PORT` | container | Port the container listens on (default 8000) |

In production the backend **refuses to start** with missing or unsafe values, and it does not
publish `/docs` or `/openapi.json`.

## Roles and permissions

Authorization lives in one file: `backend/app/services/authorization.py`.

| Role | Modules | `products:write` | `orders:create` | `orders:cancel` |
|---|---|:-:|:-:|:-:|
| `pending` | none | | | |
| `seller` | CRM, ERP | | ✓ | |
| `warehouse` | ERP | ✓ | | |
| `manager` | CRM, ERP, BI | ✓ | ✓ | ✓ |
| `admin` | CRM, ERP, BI, Admin | ✓ | ✓ | ✓ |

The frontend shows or hides buttons from `/api/me`, but **the backend enforces every rule**.

## API reference

All routes need `Authorization: Bearer <access token>` except the two health checks.

| Method | Path | Requires |
|---|---|---|
| GET | `/api/health`, `/api/health/database` | public |
| GET | `/api/me` | signed in |
| GET | `/api/dashboard/summary` | signed in (blocks filtered by the role's modules) |
| GET | `/api/crm/status`, `/api/erp/status`, `/api/bi/status` | the module |
| GET, PATCH | `/api/admin/users`, `/api/admin/users/{id}/role` | `admin` |
| GET, POST | `/api/crm/customers` | CRM |
| GET, PATCH, DELETE | `/api/crm/customers/{id}` | CRM (delete: 409 if the customer has orders) |
| GET, POST | `/api/erp/products` | ERP (POST: `products:write`) |
| GET, PATCH | `/api/erp/products/{id}` | ERP (PATCH: `products:write`) |
| POST | `/api/erp/products/{id}/stock` | `products:write` |
| GET | `/api/erp/orders?status=&customer_id=&limit=&offset=`, `/api/erp/orders/{id}` | ERP |
| POST | `/api/erp/orders` | `orders:create` |
| POST | `/api/erp/orders/{id}/cancel` | `orders:cancel` |
| GET | `/api/bi/overview?days=30` | BI (1 to 365 days) |

Status codes: 401 invalid or missing token, 403 no access, 404 not found, 409 business conflict
(duplicate, not enough stock, already cancelled, customer with orders), 422 invalid input,
503 database or auth service unavailable (details only in server logs).

## Database

| Migration | Content |
|---|---|
| 001–002 | `profiles` table, sign-up trigger, row level security and early adjustments |
| 003 | `customers` |
| 004 | `products`, `stock_movements`, function `adjust_product_stock` |
| 005 | `orders`, `order_items`, functions `create_order` and `cancel_order` (one transaction each) |
| 006 | function `bi_overview` (all BI indicators) |
| 007 | function `dashboard_summary` |
| 008 | least privilege on `profiles` |

Business tables are closed to the browser: RLS enabled, no grants to `anon` or `authenticated`.
Only the backend (secret key) reads or writes them. Money is `numeric(12,2)` in the database,
`Decimal` in Python and text (`"68001.00"`) in JSON. Days are grouped in `America/Bogota`
(constant in `backend/app/repositories/bi.py`).

## Testing

```bash
cd backend && uv run pytest        # 330 tests, ~99 % coverage
```

Database tests, run in the Supabase SQL Editor (they roll back everything they create):

| File | Expected result |
|---|---|
| `sql_tests/orders_rollback_test.sql` | error `TEST OK: 17 checks passed` |
| `sql_tests/integration_flow_test.sql` | error `TEST OK: 24 checks passed` |
| `sql_tests/security_audit.sql` | row `RESUMEN: 0 problema(s) encontrado(s)` |

## Documentation

The full documentation (architecture, roles, API, database, deployment, security checklist)
lives in `docs/` and is published with [MkDocs](https://www.mkdocs.org).

To read it in your browser:

```bash
cd backend
uv sync
uv run mkdocs serve -f ../mkdocs.yml -a 127.0.0.1:8001
```

Open http://127.0.0.1:8001. The page refreshes as you edit the files in `docs/`.

To generate the static site (it is created in `site/`, which is not committed):

```bash
cd backend
uv run mkdocs build -f ../mkdocs.yml
```

## Security

See `docs/security-checklist.md`. In short: secret key only in the backend; tokens verified
against the project's public keys (signature, expiry, audience, issuer); roles from the database;
input validated on the server; CORS limited; RLS everywhere; atomic database functions;
no `innerHTML` in the frontend; generic error messages (details only in logs).

## Deployment

See `docs/deployment.md`.

## Troubleshooting

- **503 on a new feature:** the matching migration was not executed. The backend log names the
  missing table or function.
- **401 right after login:** the browser and the backend must use the same Supabase project.
- **CORS error in the browser:** add the exact frontend address to `CORS_ORIGINS` and restart.
- **The backend does not start in production:** read the message; it names the unsafe setting.

## Known limitations

- Order forms load the first 100 customers and products (a search box would replace them).
- Inventory value uses the sale price: purchase cost is not stored.
- Email confirmation is off by default (see `docs/deployment.md` to enable it).
- No Content-Security-Policy yet, and no rate limiting beyond what Supabase Auth provides.

## Project history

Built in 12 stages: 1 plan, 2 environment, 3 login/register UI, 4 FastAPI backend,
5 Supabase connection, 6 authentication, 7 roles and admin, 8 CRM, 9 ERP (products and orders),
10 BI, 11 integration, 12 hardening, tests, documentation and deployment preparation.
