# Historia y pendientes

## Etapas

| Etapa | Contenido |
|---|---|
| 1 | Plan del sistema |
| 2 | Entorno de desarrollo |
| 3 | Interfaz de inicio de sesión y registro |
| 4 | Backend con FastAPI |
| 5 | Conexión con Supabase |
| 6 | Autenticación |
| 7 | Roles y administración |
| 8 | CRM |
| 9 | ERP: productos y pedidos |
| 10 | BI |
| 11 | Integración y dashboard |
| 12 | Seguridad, pruebas finales, documentación y preparación del despliegue |

## Limitaciones conocidas

- Los formularios de pedido cargan los primeros 100 clientes y productos (un buscador lo mejoraría).
- El valor del inventario usa el precio de venta, porque no se guarda el costo de compra.
- La confirmación de correo está desactivada por defecto.
- No hay política de seguridad de contenido (CSP) ni límite de peticiones propio.

## Ideas para después

- Publicar backend y frontend (ver [Despliegue](deployment.md)).
- Activar la confirmación de correo con SMTP propio.
- Registro de auditoría de cambios.
- Costos de compra para calcular márgenes reales en BI.
