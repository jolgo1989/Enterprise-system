# Enterprise System

Aplicación web **educativa** que integra tres áreas de una empresa que vende productos:

| Módulo | Para qué sirve | Qué incluye |
|---|---|---|
| **ERP** | Operar el negocio | Productos, inventario, pedidos con descuento automático de stock |
| **CRM** | Atender clientes | Clientes: crear, buscar, editar, eliminar y ver sus pedidos |
| **BI** | Entender el negocio | Indicadores calculados con datos reales: ventas por día, productos y clientes top, stock bajo |

Además hay **cuentas** (registro, inicio de sesión), un **panel de administración** para asignar roles y un **dashboard** con números reales según el rol.

!!! info "Cómo se construyó"
    El proyecto se hizo por etapas, con seguridad y pruebas en cada una. Mira la
    [historia](roadmap.md) para ver el recorrido.

## Vista rápida

```mermaid
flowchart LR
    B[Navegador<br/>HTML, CSS, JS] -->|registro e inicio de sesión| A[Supabase Auth]
    A -->|token de acceso| B
    B -->|petición + token| F[Backend FastAPI]
    F -->|clave secreta| D[(Supabase Postgres)]
```

## Tecnologías

- **Frontend:** HTML5, CSS3, JavaScript (módulos ES), Motion y supabase-js desde CDN
- **Backend:** Python 3.13, FastAPI, Uvicorn, Pydantic, PyJWT, gestionado con `uv`
- **Base de datos y autenticación:** Supabase (PostgreSQL y Auth)

## Por dónde empezar

1. [Primeros pasos](getting-started.md): instalar y ejecutar el proyecto.
2. [Arquitectura](architecture.md): cómo se conectan las piezas y por qué es seguro.
3. [Roles y permisos](roles.md): quién puede hacer qué.
