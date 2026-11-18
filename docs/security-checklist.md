# Lista de seguridad

Ejecútala antes de cada despliegue. Cada punto tiene una forma de verificarlo.

## Secretos

**1. `.env` está ignorado por Git.** Debe imprimir una regla:

```bash
git check-ignore -v backend/.env
```

**2. Ningún `.env` fue subido al repositorio.** No debe imprimir nada:

```bash
git ls-files | grep -E "(^|/)\.env$"
```

**3. No hay clave secreta en el frontend.** No debe imprimir nada:

```bash
grep -rniE "sb_secret|service_role|secret_key" frontend/
```

!!! danger "Si una clave se filtró"
    Primero **rótala** (crea una nueva en Supabase, actualiza el servicio y revoca la vieja).
    Después limpia el historial de Git.

## Frontend

**1. Sin APIs inseguras del DOM.** Solo pueden aparecer comentarios:

```bash
grep -rnE "innerHTML|outerHTML|insertAdjacentHTML|document\.write|eval\(" frontend/assets frontend/pages
```

**2. Librerías del CDN con versión exacta.** Todas deben mostrar `@x.y.z`:

```bash
grep -rn "cdn.jsdelivr" frontend/
```

??? note "Opcional: integridad de los scripts externos (SRI)"
    Con `integrity`, el navegador bloquea un script si alguien lo alterara. Calcula el hash tú mismo:

    ```bash
    curl -s "https://cdn.jsdelivr.net/npm/motion@12.43.0/dist/motion.js" \
      | openssl dgst -sha384 -binary | openssl base64 -A
    ```

    Añade `integrity="sha384-<resultado>"` y `crossorigin="anonymous"` a la etiqueta `<script>`.
    Si el hash es incorrecto, el navegador bloquea el script y la aplicación deja de funcionar.

## Backend

| Revisión | Cómo |
|---|---|
| Toda ruta exige token | `uv run pytest tests/test_hardening.py` |
| Producción rechaza ajustes inseguros | Mismas pruebas, grupo `unsafe_production_settings` |
| Documentación oculta en producción | `curl -i https://<api>/docs` devuelve 404 |
| CORS limitado | `curl -i https://<api>/api/health -H "Origin: https://evil.example"` no trae `access-control-allow-origin` |
| Dependencias sin vulnerabilidades conocidas | Ejecutar `pip-audit` sobre las dependencias de producción |

## Base de datos

| Revisión | Cómo |
|---|---|
| RLS activo, sin permisos de más, sin funciones expuestas | Ejecuta `sql_tests/security_audit.sql`: debe decir `0 problema(s)` |
| Las reglas de negocio se cumplen | `orders_rollback_test.sql` (17) e `integration_flow_test.sql` (24) |
| La clave publicable no alcanza datos de negocio | Las dos llamadas `curl` de abajo deben fallar |

```bash
# Ambas deben fallar con 401/403 "permission denied"
curl -i "https://<ref>.supabase.co/rest/v1/orders?select=*" \
  -H "apikey: <clave publicable>" -H "Authorization: Bearer <token de un usuario>"

curl -i -X POST "https://<ref>.supabase.co/rest/v1/rpc/create_order" \
  -H "apikey: <clave publicable>" -H "Authorization: Bearer <token de un usuario>" \
  -H "Content-Type: application/json" \
  -d '{"p_customer_id":"<id>","p_user_id":"<id>","p_notes":null,"p_items":[]}'
```

## Prueba de aceptación por rol

Es la comprobación final. Crea un usuario por rol (cámbialos desde la página **Users**) y
verifica cada fila. Usa una ventana de incógnito por usuario para no cerrar sesión cada vez.

| Rol | Debe poder | NO debe poder |
|---|---|---|
| `pending` | Ver el dashboard con el mensaje "un administrador debe asignarte un rol" | Abrir ningún módulo (las páginas lo devuelven al dashboard); la API responde 403 |
| `seller` | Crear clientes y pedidos; ver los pedidos de un cliente | Cancelar pedidos (sin botón; 403 por API), editar productos, ver Indicadores o Users, ver ventas en el dashboard |
| `warehouse` | Ver productos y pedidos; crear y editar productos; ajustar stock | Crear pedidos (sin botón; 403), ver Clientes, Indicadores o Users |
| `manager` | Todo lo del vendedor, además editar productos, cancelar pedidos, ver Indicadores y ventas en el dashboard | Ver Users, cambiar roles |
| `admin` | Todo lo del gerente y cambiar roles | No aplica |

## Pendientes aceptados (proyecto educativo)

- Sin política de seguridad de contenido (CSP).
- Sin límite de peticiones propio (Supabase Auth limita los intentos de inicio de sesión).
- Sin registro de auditoría de quién cambió qué, salvo el libro de movimientos de stock.
