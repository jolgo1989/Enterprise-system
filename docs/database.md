# Base de datos

## Migraciones

Se aplican **a mano, en orden**, en el SQL Editor de Supabase. Una migración ya aplicada
**no se edita nunca**: un cambio es un archivo nuevo con el siguiente número.

| Migración | Contenido |
|---|---|
| 001 y 002 | Tabla `profiles`, trigger de registro, seguridad por filas (RLS) y ajustes iniciales |
| 003 | `customers` (clientes) |
| 004 | `products`, `stock_movements` y la función `adjust_product_stock` |
| 005 | `orders`, `order_items` y las funciones `create_order` y `cancel_order` |
| 006 | La función `bi_overview` (todos los indicadores) |
| 007 | La función `dashboard_summary` |
| 008 | Mínimo privilegio sobre `profiles` |

## Patrón de seguridad de las tablas

Cada tabla de negocio sigue el mismo patrón:

1. **RLS activado.**
2. **Permisos retirados** a `anon` y `authenticated`.
3. **Permisos concedidos solo a `service_role`**, que es lo que usa el backend.

Resultado: con la clave publicable del navegador no se puede leer ni escribir ninguna tabla de negocio.
La única excepción es que un usuario puede **leer su propia fila** de `profiles`.

## Funciones de Postgres

La lógica que debe ser atómica (todo o nada) vive en funciones que el backend llama con `rpc`:

| Función | Qué hace |
|---|---|
| `adjust_product_stock` | Ajusta el stock y anota el movimiento en el libro de inventario |
| `create_order` | Crea el pedido, sus líneas y descuenta stock, en una transacción |
| `cancel_order` | Cancela el pedido y devuelve el stock, en una transacción |
| `bi_overview(p_days, p_timezone)` | Calcula todos los indicadores de BI |
| `dashboard_summary(p_timezone)` | Calcula los números del dashboard |

Todas fijan `search_path` vacío y solo `service_role` puede ejecutarlas. Sus errores de negocio
usan códigos propios (`PS001` a `PS008`) que el backend traduce a respuestas 404 o 409.

## Dinero y fechas

- Dinero: `numeric(12,2)`.
- Los días se agrupan en la zona horaria `America/Bogota`.

## Pruebas de la base de datos

Se ejecutan en el SQL Editor y deshacen todo lo que crean:

| Archivo | Resultado esperado |
|---|---|
| `sql_tests/orders_rollback_test.sql` | Error con el texto `TEST OK: 17 checks passed` |
| `sql_tests/integration_flow_test.sql` | Error con el texto `TEST OK: 24 checks passed` |
| `sql_tests/security_audit.sql` | Fila `RESUMEN: 0 problema(s) encontrado(s)` |

!!! note "¿Un error que dice TEST OK?"
    Sí, es intencional: la prueba termina con un error para que Postgres deshaga todo lo que creó.
