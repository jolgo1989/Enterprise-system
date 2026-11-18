# Arquitectura

## Las tres piezas

```mermaid
flowchart TB
    subgraph Navegador
        UI[Páginas HTML + módulos JS]
    end
    subgraph Supabase
        AUTH[Auth]
        DB[(Postgres)]
    end
    subgraph Backend
        API[FastAPI]
    end
    UI -- "1. registro / login" --> AUTH
    AUTH -- "2. token de acceso (JWT)" --> UI
    UI -- "3. petición con Bearer token" --> API
    API -- "4. verifica el token y lee el rol" --> DB
    API -- "5. consulta o ejecuta una función" --> DB
```

## Reglas de oro

1. **El navegador nunca recibe la clave secreta.** Solo conoce la URL y la clave publicable.
2. **El navegador solo puede leer su propia fila de `profiles`**, y solo leer. Todo lo demás pasa por el backend.
3. **El rol sale siempre de la base de datos**, nunca del token ni del navegador.
4. **Toda validación se hace en el servidor.** Los botones ocultos son comodidad, no seguridad.
5. **Las reglas de negocio críticas son atómicas**: viven en funciones de Postgres.

## Cómo se autentica una petición

```mermaid
sequenceDiagram
    participant N as Navegador
    participant F as FastAPI
    participant J as Claves públicas (JWKS)
    participant D as Postgres
    N->>F: GET /api/erp/orders (Bearer token)
    F->>J: obtiene la clave para verificar la firma
    F->>F: comprueba firma, caducidad, audiencia y emisor
    F->>D: lee el rol en profiles
    F->>F: ¿el rol tiene el módulo o el permiso?
    F-->>N: 200 con datos, o 401 / 403
```

!!! note "Qué significan los códigos"
    **401**: token ausente o inválido. **403**: token válido pero sin acceso.
    **503**: Supabase o la base de datos no está disponible (un fallo de red nunca se
    muestra como "token inválido" para no cerrar sesiones sin motivo).

## Capas del backend

| Capa | Carpeta | Responsabilidad |
|---|---|---|
| Rutas | `app/api/routes/` | Reciben la petición y devuelven la respuesta |
| Autenticación | `app/api/deps.py` | Verifican el token y exigen módulo o permiso |
| Autorización | `app/services/authorization.py` | Un solo archivo con roles, módulos y permisos |
| Repositorios | `app/repositories/` | Todo el acceso a la base de datos |
| Esquemas | `app/schemas/` | Validación de entrada y forma de la salida (Pydantic) |
| Configuración | `app/core/` | Ajustes y verificación del token |

## Decisiones de diseño

- **Dinero:** `numeric(12,2)` en Postgres, `Decimal` en Python y texto (`"68001.00"`) en JSON, para evitar errores de redondeo de los decimales binarios.
- **Zona horaria del negocio:** los días se agrupan en `America/Bogota` (constante en `app/repositories/bi.py`).
- **Pedidos:** guardan una copia del precio y del nombre del producto al momento de la venta, así que un cambio de precio no altera pedidos antiguos.
- **Cancelar un pedido** devuelve el stock en la misma transacción.
- **Respuestas de error genéricas:** el detalle técnico queda en los registros del servidor, no en la respuesta.
