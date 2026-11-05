# Enterprise System

Educational web application that shows how three enterprise systems work together:

- **ERP** (Enterprise Resource Planning): products, inventory, orders and sales.
- **CRM** (Customer Relationship Management): customers and their interactions.
- **BI** (Business Intelligence): indicators and reports built from real data.

## Tech stack

- Frontend: HTML5, CSS3 and JavaScript (modular, no framework).
- Backend: Python, FastAPI, Uvicorn, Pydantic, managed with `uv`.
- Database and authentication: Supabase (PostgreSQL + Supabase Auth).

## Project status

- [x] Stage 2: environment and folder structure
- [x] Stage 3: login and registration interface
- [x] Stage 4: FastAPI project
- [x] Stage 5: Supabase connection

## Running the backend

````bash
cd backend
cp .env.example .env
uv sync
uv run uvicorn app.main:app --reload --port 8000
```​
```

Luego, desde `~/projects/enterprise-system`:

```bash
git add .
git status
```

Antes de confirmar, revisa `git status`: deben aparecer `pyproject.toml`, `uv.lock`, `.env.example`, `app/` y `tests/`. **No deben aparecer `.env` ni `.venv`.** Si aparecen, detente y avísame. Luego:

```bash
git commit -m "feat(backend): add FastAPI project with health endpoint and CORS"
```

## Criterio de finalización

Puedes pasar a la etapa 5 (conexión con Supabase) cuando:

- `uv run pytest` muestra `3 passed`.
- `/api/health` y `/docs` responden en el navegador.
- El `fetch` desde `localhost:5500` funciona y desde un puerto no autorizado es bloqueado.
- `.env` no aparece en `git status` y los cambios están en un commit.

Cuando lo tengas, escribe "etapa 4 lista", o pega el error si algo falló, y empezamos con Supabase: tabla de perfiles, roles y variables de entorno.

## Supabase setup

1. Create a Supabase project.
2. Run `backend/migrations/001_create_profiles.sql` in the SQL Editor.
3. Copy `backend/.env.example` to `backend/.env` and set `SUPABASE_URL` and
   `SUPABASE_SECRET_KEY` (Project Settings > API Keys). Never commit `.env`.

- [x] Stage 6: registration, login, logout and backend token validation

## API endpoints

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | /api/health | No | Server status |
| GET | /api/health/database | No | Database connectivity |
| GET | /api/me | Bearer token | Current user and role |


- [x] Stage 7 (part 1): roles per module and protected endpoints

## Roles and modules

| Role | CRM | ERP | BI | Admin |
|---|:-:|:-:|:-:|:-:|
| pending | | | | |
| seller | x | x | | |
| warehouse | | x | | |
| manager | x | x | x | |
| admin | x | x | x | x |

Authorization is enforced in the backend (`require_module`); the interface only reflects it.


- [x] Stage 7 (part 2): admin user management (list users, assign roles)

## Admin API (role `admin` only)

| Method | Path | Description |
|---|---|---|
| GET | /api/admin/users | List users with email, name and role |
| PATCH | /api/admin/users/{id}/role | Change a user's role (not your own) |

- [x] Stage 8: CRM customers (create, list, search, edit, delete)

## CRM API (roles with CRM access: seller, manager, admin)

| Method | Path | Description |
|---|---|---|
| GET | /api/crm/customers?search=&limit=&offset= | List customers (paginated) |
| POST | /api/crm/customers | Create a customer |
| GET | /api/crm/customers/{id} | Get one customer |
| PATCH | /api/crm/customers/{id} | Update a customer (partial) |
| DELETE | /api/crm/customers/{id} | Delete a customer |

Migration 003 must be run in the Supabase SQL Editor. The `customers` table has RLS
enabled and no access for `anon` or `authenticated`: only the backend can read it.


- [x] Stage 8: CRM customers (create, list, search, edit, delete)

## CRM API (roles with CRM access: seller, manager, admin)

| Method | Path | Description |
|---|---|---|
| GET | /api/crm/customers?search=&limit=&offset= | List customers (paginated) |
| POST | /api/crm/customers | Create a customer |
| GET | /api/crm/customers/{id} | Get one customer |
| PATCH | /api/crm/customers/{id} | Update a customer (partial) |
| DELETE | /api/crm/customers/{id} | Delete a customer |

Migration 003 must be run in the Supabase SQL Editor. The `customers` table has RLS
enabled and no access for `anon` or `authenticated`: only the backend can read it.

- [x] Stage 9 (part 1): ERP products and inventory (stock ledger, write permission)

## ERP API (module `erp`; changes need the `products:write` permission)

| Method | Path | Who |
|---|---|---|
| GET | /api/erp/products?search=&include_inactive=&limit=&offset= | seller, warehouse, manager, admin |
| GET | /api/erp/products/{id} | seller, warehouse, manager, admin |
| POST | /api/erp/products | warehouse, manager, admin |
| PATCH | /api/erp/products/{id} | warehouse, manager, admin |
| POST | /api/erp/products/{id}/stock | warehouse, manager, admin |

Stock only changes through `adjust_product_stock`, a database function that updates the
stock and records the movement in one transaction. Migration 004 must be run in the
Supabase SQL Editor. Money is exact (`numeric(12,2)` in Postgres, `Decimal` in Python,
text in JSON).

- [x] Stage 9 (part 2): ERP orders with atomic stock decrease and cancellation

## Permissions

| Role | View products and orders | products:write | orders:create | orders:cancel |
|---|:-:|:-:|:-:|:-:|
| seller | x | | x | |
| warehouse | x | x | | |
| manager | x | x | x | x |
| admin | x | x | x | x |

## Orders API (module `erp`)

| Method | Path | Permission |
|---|---|---|
| GET | /api/erp/orders?status=&limit=&offset= | erp module |
| GET | /api/erp/orders/{id} | erp module |
| POST | /api/erp/orders | orders:create |
| POST | /api/erp/orders/{id}/cancel | orders:cancel |

Orders are created and cancelled by the database functions `create_order` and
`cancel_order`, each in a single transaction: the stock never changes unless the whole
order succeeds. Prices are always read from the database and copied into the order items.
Migration 005 must be run in the Supabase SQL Editor; `backend/sql_tests/orders_rollback_test.sql`
checks the rules and rolls everything back.


- [x] Stage 10: BI indicators from real data (sales by day, rankings, low stock)

## BI API (module `bi`, roles manager and admin)

| Method | Path | Notes |
|---|---|---|
| GET | /api/bi/overview?days=30 | Read-only; `days` from 1 to 365 (default 30) |

All indicators are calculated by the database function `bi_overview` (migration 006) from
completed orders, order items, products, customers and stock movements. Days are grouped
in the store's time zone (`America/Bogota`, set in `app/repositories/bi.py`). Cancelled orders
are not sales. Inventory value uses the sale price because purchase cost is not stored yet.

- [x] Stage 11: Integration (dashboard summary, shared navigation, customer -> orders -> indicators)

## Dashboard API

| Method | Path | Notes |
|---|---|---|
| GET | /api/dashboard/summary | Any signed-in user; only the blocks of the user's modules are returned |

The summary is calculated by the database function `dashboard_summary` (migration 007).
A role without the `bi` module never receives sales numbers. `GET /api/erp/orders` also
accepts `customer_id` to list the orders of one customer.
`backend/sql_tests/integration_flow_test.sql` runs the whole journey (customer, stock, order,
dashboard, BI, cancellation) and rolls everything back.
