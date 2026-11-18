# Security checklist

Run it before every deployment. Every item has a way to verify it.

## Secrets

| Check | How |
|---|---|
| `.env` is ignored by Git | `git check-ignore -v backend/.env` prints a rule |
| No `.env` was ever committed | `git log --all --oneline -- '*.env' | head` prints nothing |
| No secret key in the frontend | `grep -rniE "sb_secret|service_role|secret_key" frontend/` prints nothing |
| Secrets are not in the Docker image | `.dockerignore` lists `.env`; `docker run --rm enterprise-api ls -a /app` shows no `.env` |

If a secret was committed: rotate it first (see the deployment guide), then clean the history.

## Frontend

| Check | How |
|---|---|
| No unsafe DOM APIs | `grep -rnE "innerHTML|outerHTML|insertAdjacentHTML|document\.write|eval\(" frontend/assets frontend/pages` prints nothing (comments aside) |
| Pages work only for the right roles | Section "Acceptance test" below |
| CDN scripts pinned to exact versions | `grep -rn "cdn.jsdelivr" frontend/pages frontend/index.html` shows `@x.y.z` everywhere |

## Backend

| Check | How |
|---|---|
| Every route needs a token | `uv run pytest tests/test_hardening.py` |
| Production refuses unsafe settings | same file, tests `unsafe_production_settings` |
| Docs hidden in production | `curl -i https://<api>/docs` returns 404 |
| CORS limited | `curl -i https://<api>/api/health -H "Origin: https://evil.example"` has no `access-control-allow-origin` |
| No known vulnerable dependencies | `cd backend && uv export --no-dev --no-hashes --frozen \| grep -v '^-e' > /tmp/req.txt && uvx pip-audit -r /tmp/req.txt --no-deps --disable-pip` |
| Errors do not leak details | tests `generic_503` in each test file |

## Database

| Check | How |
|---|---|
| RLS on, no extra privileges, no exposed functions | run `sql_tests/security_audit.sql`: `0 problema(s)` |
| Business rules hold | run `orders_rollback_test.sql` (17 checks) and `integration_flow_test.sql` (24 checks) |
| The publishable key cannot reach business data | the two `curl` calls below |

```bash
# must fail with 401/403 "permission denied"
curl -i "https://<ref>.supabase.co/rest/v1/orders?select=*" \
  -H "apikey: <publishable key>" -H "Authorization: Bearer <a user access token>"
curl -i -X POST "https://<ref>.supabase.co/rest/v1/rpc/create_order" \
  -H "apikey: <publishable key>" -H "Authorization: Bearer <a user access token>" \
  -H "Content-Type: application/json" \
  -d '{"p_customer_id":"<id>","p_user_id":"<id>","p_notes":null,"p_items":[]}'
```

## Acceptance test by role

Create one user per role (change roles from the Users page) and check:

| Role | Must be able to | Must NOT be able to |
|---|---|---|
| `pending` | see the dashboard with the "an admin must assign a role" message | open any module (pages send it back to the dashboard); API calls return 403 |
| `seller` | create customers; create orders; see the orders of a customer | cancel orders (no button; `curl` gives 403); edit products; see Indicators or Users; see sales numbers on the dashboard |
| `warehouse` | view products and orders; create and edit products; adjust stock | create orders (no button; 403); see Customers, Indicators or Users |
| `manager` | everything a seller can; edit products; cancel orders; see Indicators and sales on the dashboard | see Users; change roles |
| `admin` | everything a manager can; change roles | n/a |

## Known gaps (accepted for an educational project)

- No Content-Security-Policy.
- No rate limiting of our own (Supabase Auth limits sign-in attempts).
- No audit log of who changed what, apart from the stock movements ledger.
