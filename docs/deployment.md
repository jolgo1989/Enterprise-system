# Despliegue

Tres piezas salen a internet: la **base de datos** (Supabase), el **backend** y el **frontend**.

!!! info "Estado actual"
    El despliegue está **preparado pero no realizado**. El proyecto incluye un `Dockerfile`
    para el backend, pero todavía no se ha construido ni publicado. Los nombres de menús de
    los servicios de hosting cambian con frecuencia: sigue la idea, no el recorrido exacto.

## 0. Antes de empezar

- [ ] `uv run pytest` pasa en `backend/`
- [ ] La [lista de seguridad](security-checklist.md) está completa
- [ ] Ningún `.env` está en Git

## 1. Base de datos

Puedes reutilizar tu proyecto o crear uno **separado para producción** (recomendado si habrá datos reales).

1. Ejecuta las migraciones 001 a 008 en orden.
2. Ejecuta `security_audit.sql`: debe terminar con `0 problema(s) encontrado(s)`.
3. Crea tu primer administrador.

## 2. Backend

Variables de entorno del servicio (nunca en Git ni dentro de la imagen):

| Variable | Valor |
|---|---|
| `ENVIRONMENT` | `production` |
| `SUPABASE_URL` | `https://<ref>.supabase.co` |
| `SUPABASE_SECRET_KEY` | la clave secreta |
| `CORS_ORIGINS` | la dirección del frontend, por ejemplo `https://app.ejemplo.com` |

- Ruta de comprobación de salud: `/api/health`.
- El servicio debe escuchar en el puerto que el hosting le indique (variable `PORT`).
- Si el servicio no arranca, su registro dice qué ajuste es inseguro.

```bash
# Construcción local de la imagen (cuando uses Docker)
cd ~/projects/enterprise-system/backend
docker build -t enterprise-api .
```

!!! tip "Planes gratuitos"
    Muchos duermen el servicio cuando no hay uso: la primera petición después tarda más.

## 3. Frontend

1. Publica la carpeta `frontend/` (no hay paso de compilación). Algunos servicios leen el archivo `_headers`.
2. Cambia la dirección real en `API_BASE_URL`, dentro de `frontend/assets/js/config.js`.
3. Vuelve a publicar y abre el sitio.

## 4. Conectar las piezas

- **Backend:** `CORS_ORIGINS` igual a la dirección del frontend (esquema y dominio, sin barra final).
- **Supabase, Authentication, URL configuration:** pon la dirección del frontend como *Site URL* y quita las de `localhost` que ya no uses.

## 5. Prueba de humo

1. `https://<api>/api/health` responde bien y `https://<api>/docs` responde 404.
2. Registra un usuario nuevo: el dashboard debe decir que falta un rol.
3. Como administrador, asigna el rol `manager`.
4. Como gerente: crea un cliente y un producto con stock, crea un pedido y revisa el dashboard; cancélalo y confirma que el stock volvió.
5. Repite la prueba de [aceptación por rol](security-checklist.md#prueba-de-aceptacion-por-rol).

## 6. Opcional: confirmación de correo con SMTP propio

Está **desactivada**: los usuarios entran al registrarse. Antes de un lanzamiento público conviene activarla:

1. Configura un proveedor de correo real en Supabase (el servicio de correo integrado es solo para pruebas y muy limitado).
2. Activa "Confirm email" en el proveedor de correo.
3. **Adapta la página de registro:** con la confirmación activa, `signUp` devuelve el usuario pero **sin sesión**, así que la página debe mostrar "Revisa tu correo" en vez de ir al dashboard, y el login debe manejar "correo no confirmado".

!!! warning
    Haz el cambio en la página y pruébalo **antes** de activar la confirmación.

## 7. Actualizar

- **Backend:** vuelve a desplegar. Si el cambio necesita una migración, ejecútala **antes**.
- **Frontend:** vuelve a publicar los archivos.
- Las migraciones aplicadas nunca se editan: un cambio es un archivo nuevo.

## Problemas frecuentes

| Síntoma | Causa probable |
|---|---|
| El servicio se reinicia de inmediato | Ajuste de producción inseguro o faltante (lee el registro) |
| Error de CORS | `CORS_ORIGINS` no coincide exactamente con la dirección del frontend |
| 401 en todas las peticiones | Frontend y backend usan proyectos de Supabase distintos |
| 503 en pedidos, BI o dashboard | Falta una migración en ese proyecto de Supabase |
| Scripts bloqueados en el navegador | Hash `integrity` incorrecto en un script del CDN |
