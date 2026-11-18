# Frontend

JavaScript con **módulos ES**, sin paso de compilación. Se sirve como archivos estáticos.

!!! note
    Esta página describe la organización prevista. Si tu estructura difiere en algún nombre, ajusta la tabla.

## Estructura

```text
frontend/
├── index.html                login y registro
├── _headers                  cabeceras de seguridad para el hosting estático
├── pages/                    dashboard, crm, erp, orders, bi, admin
└── assets/
    ├── css/
    └── js/
        ├── config.js         URL de Supabase, clave publicable y API_BASE_URL
        ├── services/         llamadas a la API (una por área)
        ├── components/       dibujo de tablas, tarjetas y gráficos
        └── pages/            lógica de cada página
```

## Capas del frontend

| Capa | Responsabilidad |
|---|---|
| `services/` | Hablan con el backend. Devuelven `{ ok, data }` o `{ ok: false, status, detail }` |
| `components/` | Construyen elementos del DOM a partir de datos |
| `pages/` | Conectan servicios y componentes con cada pantalla |

## Reglas

- **Solo `textContent`**, nunca `innerHTML`: un dato malicioso guardado en la base de datos no puede inyectar código en la página.
- **La clave secreta jamás aparece** en el frontend; solo la publicable.
- El navegador oculta botones según `/api/me`, pero **el backend aplica siempre las reglas**.
- Los avisos usan un borde o sombra de color en lugar de `opacity`, porque Motion escribe `opacity` en línea.

## Configuración por entorno

```javascript
const isLocal = ["localhost", "127.0.0.1"].includes(window.location.hostname);

export const API_BASE_URL = isLocal
  ? "http://localhost:8000"
  : "https://TU-API.ejemplo.com";
```

## Librerías externas (CDN)

| Librería | Versión fijada |
|---|---|
| Motion | 12.43.0 |
| supabase-js | 2.117.2 |

Se fijan versiones exactas para que una actualización no rompa la aplicación sin aviso.
Opcionalmente se puede añadir `integrity` (SRI); ver la [lista de seguridad](security-checklist.md).
