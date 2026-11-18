# Pruebas

## Backend (pytest)

```bash
cd ~/projects/enterprise-system/backend
uv run pytest
```

Resultado de referencia: **330 pruebas pasan**, con cobertura de alrededor del **99 %**.

Las pruebas usan un cliente de Supabase falso (`tests/support.py`), así que no tocan tu base de datos real.

| Archivo | Qué vigila |
|---|---|
| `tests/test_hardening.py` | Cada ruta del esquema OpenAPI exige token (salvo las dos públicas), CORS, cabeceras y configuración de producción |
| `tests/test_auth_failures.py` | Si Supabase no responde, la API contesta 503 y no un falso 401 |
| Pruebas por área | Reglas de CRM, ERP, pedidos, BI y dashboard por rol |

!!! tip "La prueba que protege el futuro"
    Si mañana añades una ruta sin protección, `test_no_route_answers_without_a_token` falla.
    Solo las rutas listadas en `PUBLIC_ROUTES` pueden ser públicas, y añadir una exige hacerlo a propósito.

## Base de datos

Se ejecutan en el SQL Editor. Ver [Base de datos](database.md#pruebas-de-la-base-de-datos).

## Frontend

Se prueba a mano con un usuario de cada rol. Ver la
[prueba de aceptación por rol](security-checklist.md#prueba-de-aceptacion-por-rol).

## Calidad del código

- **Biome** da formato y revisa el JavaScript del frontend.
- `pip-audit` busca vulnerabilidades conocidas en las dependencias del backend.
