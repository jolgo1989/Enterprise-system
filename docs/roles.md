# Roles y permisos

Toda la autorización vive en un solo archivo: `backend/app/services/authorization.py`.
Un usuario nuevo empieza como `pending` (sin acceso a nada) hasta que un administrador le asigna un rol.

## Módulos por rol

| Rol | CRM | ERP | BI | Admin |
|---|:-:|:-:|:-:|:-:|
| `pending` | | | | |
| `seller` | ✓ | ✓ | | |
| `warehouse` | | ✓ | | |
| `manager` | ✓ | ✓ | ✓ | |
| `admin` | ✓ | ✓ | ✓ | ✓ |

## Permisos de escritura

| Rol | `products:write` | `orders:create` | `orders:cancel` |
|---|:-:|:-:|:-:|
| `pending` | | | |
| `seller` | | ✓ | |
| `warehouse` | ✓ | | |
| `manager` | ✓ | ✓ | ✓ |
| `admin` | ✓ | ✓ | ✓ |

## Cómo se aplica

- Un módulo se exige con la dependencia `require_module`; una acción con `require_permission`.
- El frontend usa `/api/me` para mostrar u ocultar botones y enlaces.
- **El backend decide siempre.** Si alguien se salta la pantalla y llama a la API, recibe 403.

!!! tip "Para añadir un rol o permiso"
    Edita únicamente `authorization.py` y añade sus pruebas. No debe haber reglas de roles repartidas por el código.
