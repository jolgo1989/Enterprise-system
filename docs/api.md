# API

Todas las rutas necesitan `Authorization: Bearer <token de acceso>`, salvo las dos de salud.
En desarrollo la documentación interactiva está en `http://localhost:8000/docs`.

## Rutas

| Método | Ruta | Requiere |
|---|---|---|
| GET | `/api/health`, `/api/health/database` | pública |
| GET | `/api/me` | sesión iniciada |
| GET | `/api/dashboard/summary` | sesión iniciada (los bloques dependen de los módulos del rol) |
| GET | `/api/crm/status`, `/api/erp/status`, `/api/bi/status` | el módulo |
| GET | `/api/admin/users` | `admin` |
| PATCH | `/api/admin/users/{id}/role` | `admin` |
| GET, POST | `/api/crm/customers` | CRM |
| GET, PATCH, DELETE | `/api/crm/customers/{id}` | CRM |
| GET, POST | `/api/erp/products` | ERP (POST: `products:write`) |
| GET, PATCH | `/api/erp/products/{id}` | ERP (PATCH: `products:write`) |
| POST | `/api/erp/products/{id}/stock` | `products:write` |
| GET, POST | `/api/erp/orders` | ERP (POST: `orders:create`) |
| GET | `/api/erp/orders/{id}` | ERP |
| POST | `/api/erp/orders/{id}/cancel` | `orders:cancel` |
| GET | `/api/bi/overview?days=30` | BI (de 1 a 365 días) |

## Códigos de respuesta

| Código | Significado |
|---|---|
| 200, 201, 204 | Todo bien |
| 401 | Token ausente o inválido |
| 403 | Token válido, pero el rol no tiene acceso |
| 404 | No existe lo que se pidió |
| 409 | Conflicto de negocio: duplicado, stock insuficiente, pedido ya cancelado, cliente con pedidos |
| 422 | Datos de entrada inválidos |
| 503 | Base de datos o servicio de autenticación no disponible |

## Convenciones

- El dinero viaja como **texto** (`"68001.00"`), nunca como número decimal.
- Las listas aceptan `limit` y `offset`; los pedidos también `status` y `customer_id`.
- Los mensajes de error son genéricos; el detalle técnico queda en los registros del servidor.
