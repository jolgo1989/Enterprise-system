# Primeros pasos

## Requisitos

- Python 3.13 o superior
- [uv](https://docs.astral.sh/uv/)
- Git
- Un proyecto de Supabase

## 1. Preparar Supabase

1. Crea un proyecto en Supabase.
2. En el **SQL Editor**, ejecuta **en orden** todos los archivos de `backend/migrations/` (001 a 008).
3. Copia la URL del proyecto, la clave **publicable** y la clave **secreta** (Project Settings, API Keys).

!!! warning "Guardar el archivo no es ejecutarlo"
    Una migración solo tiene efecto cuando la ejecutas en el SQL Editor. Si olvidas una,
    verás errores 503 en la función que la necesita.

## 2. Configurar el backend

```bash
cd ~/projects/enterprise-system/backend
cp .env.example .env
```

Edita `.env` y rellena `SUPABASE_URL` y `SUPABASE_SECRET_KEY`.

!!! danger "Nunca subas `.env` a Git"
    La clave secreta salta las reglas de seguridad de la base de datos. Solo vive en el
    backend (o en las variables de entorno de tu hosting), jamás en el frontend.

## 3. Configurar el frontend

En `frontend/assets/js/config.js` coloca la URL de Supabase, la clave **publicable**
(pública por diseño) y revisa `API_BASE_URL`.

## 4. Ejecutar

=== "Backend"

    ```bash
    cd ~/projects/enterprise-system/backend
    uv sync
    uv run uvicorn app.main:app --reload --port 8000
    ```

=== "Frontend"

    ```bash
    cd ~/projects/enterprise-system/frontend
    python3 -m http.server 5500
    ```

Abre <http://localhost:5500>. La documentación interactiva de la API está en
<http://localhost:8000/docs> (solo en desarrollo).

## 5. Crear el primer administrador

Regístrate desde la página de registro y luego, en el SQL Editor:

```sql
update public.profiles set role = 'admin'
 where id = (select id from auth.users where email = 'tu-correo@ejemplo.com');
```

Desde ese momento puedes asignar roles a los demás usuarios desde la página **Users**.

## Variables de configuración

| Variable | Dónde | Significado |
|---|---|---|
| `ENVIRONMENT` | backend | `development` (por defecto) o `production` |
| `CORS_ORIGINS` | backend | Direcciones del frontend separadas por coma. En producción: solo `https://`, sin `*` |
| `SUPABASE_URL` | backend | `https://<ref>.supabase.co` (obligatoria en producción) |
| `SUPABASE_SECRET_KEY` | backend | Clave secreta. Solo backend |

En producción el backend **se niega a arrancar** si falta algo o es inseguro, y no publica
`/docs` ni `/openapi.json`.

## Si algo falla

| Síntoma | Causa probable |
|---|---|
| 503 en pedidos, indicadores o dashboard | Falta ejecutar una migración |
| 401 justo después de iniciar sesión | Frontend y backend usan proyectos de Supabase distintos |
| Error de CORS en el navegador | La dirección exacta del frontend no está en `CORS_ORIGINS` |
| El backend no arranca en producción | Lee el mensaje: nombra el ajuste inseguro |
