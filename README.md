# CENIPA / Odoo 15

El sitio se publica en **http://plataformaeducativa.cenipa.gob.ve:9069** mediante Nginx. Nginx sirve HTTP directamente en el puerto 9069, sin redirecciones HTTPS ni certificados TLS. Odoo (8069/8072) y PostgreSQL no publican puertos en el host.

## Puesta en marcha / actualización

1. Configure `.env` con las credenciales existentes de PostgreSQL (ver `.env.example`). No cambie la contraseña de una base existente simplemente editando este archivo. `ODOO_IMAGE` permite conservar la imagen mantenida de su despliegue.
2. Respaldando previamente la base de datos y `odoo-web-data`, actualice los módulos de la base existente durante una ventana de mantenimiento (sustituya `NOMBRE_BASE`):

   ```sh
   docker compose -f docker-compose.odoo.yaml stop nginx web
   docker compose -f docker-compose.odoo.yaml up -d db
   docker compose -f docker-compose.odoo.yaml run --rm web -d NOMBRE_BASE -u web_drivers,custom_quiz_elearning --stop-after-init --workers=0
   docker compose -f docker-compose.odoo.yaml up -d
   docker compose -f docker-compose.odoo.yaml exec nginx nginx -t
   ```

   En una base nueva utilice `-i` en lugar de `-u`. Mantenga la imagen PostgreSQL 17 para un directorio `pg-data` existente de esa versión.
3. Configure `web.base.url` en Odoo como `http://plataformaeducativa.cenipa.gob.ve:9069` y `web.base.url.freeze=True`. Para generar informes sin salir a Internet, puede usar `report.url=http://127.0.0.1:8069`. Verifique cursos, videos, descargas y certificados después de actualizar.

El acceso de usuarios internos (incluidos tutores con permisos internos) requiere una dirección local: loopback, LAN privada IPv4 o IPv6 ULA. Los rangos están en `config/nginx/admin-networks.conf`. El portal y su login siguen disponibles públicamente. Las sesiones administrativas existentes también se rechazan fuera de la red local. La API `/web/session/authenticate` es local; la web pública usa el formulario de login. XML-RPC y JSON-RPC externos están deshabilitados: las integraciones deben ejecutarse en un entorno interno revisado, no reabrir puertos de Odoo al público.

Nginx debe recibir directamente las conexiones de los clientes. Sobrescribe los encabezados reenviados y la marca de acceso local. Si existe un balanceador externo con dirección privada, configure primero una cadena de confianza de IP real: permitir su dirección como cliente haría parecer locales todas las solicitudes. No confíe en `X-Forwarded-For` enviado libremente por Internet.

El arranque genera una configuración temporal privada con las credenciales y una contraseña maestra aleatoria; ya no hay una contraseña maestra fija en el repositorio. El administrador de bases de datos HTTP permanece bloqueado. Los límites de memoria y los dos workers de Odoo son valores iniciales que deben ajustarse a la capacidad del servidor.

## Informe de seguimiento

| Punto | Implementación |
|---|---|
| 1. Validación | Longitudes, correos, teléfonos, identificación, fechas, opciones y referencias en registro/perfil; validación de formularios de proyectos antes de escribir, autorización por proyecto y lista de campos permitidos. Perfil/documentos usan savepoints; cargas requieren CSRF, límite de tamaño y firma PDF/PNG/JPEG. |
| 2. Werkzeug (el informe lo marca corregido) | **No se presupone corregido en la imagen del repositorio.** La imagen oficial `odoo:15.0` probada contiene Werkzeug 1.0.1. Configure `ODOO_IMAGE` con la imagen parcheada de producción y verifique sus dependencias. Actualizar a Werkzeug 3 directamente rompe APIs utilizadas por Odoo 15; la modernización completa de Odoo requiere una migración separada. Ocultar la versión no actualiza la biblioteca. |
| 3. Administración | Nginx restringe `/web`; Odoo restringe autenticación y reutilización de sesiones internas a la red local. Sin puertos directos de aplicación/base de datos. |
| 4. Información del servidor | Sin versión Nginx/encabezados del upstream; errores HTTP genéricos y eliminación de trazas JSON-RPC; errores de perfil/cargas/productos no devuelven excepciones. |
| 5. Fuerza bruta | Zona Nginx compartida entre workers: 5 POST/minuto por IP con ráfaga inicial de 5, respuesta 429. Se mantiene el cooldown nativo de Odoo. |
| 6. Cabeceras | CSP, nosniff, SAMEORIGIN, Referrer-Policy y Permissions-Policy, incluso en errores. CSP conserva inline/eval que requiere Odoo 15; permite YouTube/Vimeo. Revise proveedores adicionales si existen en la base de producción. |
| 7 y 9. Métodos | OPTIONS, TRACE y TRACK responden 405. |
| 8. Cookies | `session_id`: HttpOnly y SameSite=Lax. Cookies de preferencias: SameSite=Lax. Se elimina Secure para permitir sesiones por HTTP, según la configuración solicitada. |
| 10. XML | Bloqueo de archivos `.xml` directos y de XML-RPC. QWeb compilado `/web/webclient/qweb/<hash>` se conserva porque Odoo lo requiere. Las cargas estudiantiles no aceptan XML/HTML. No se añade ningún parser XML de entrada. |

Las correcciones están en el código; el cierre del informe requiere desplegarlas y repetir la evaluación contra el sitio real. Este repositorio no contiene la base ni las credenciales de producción.

## Verificación

```sh
python3 -m unittest discover -s tests -v
# En una base de pruebas con los módulos instalados:
docker compose -f docker-compose.odoo.yaml run --rm web -d BASE_PRUEBAS -u web_drivers,custom_quiz_elearning --test-enable --test-tags /web_drivers,/custom_quiz_elearning --stop-after-init --workers=0
```

Las pruebas HTTP de `tests/test_security_http.py` se activan con `CENIPA_TEST_URL`. Ejecútelas contra un despliegue aislado cuyo archivo de redes locales esté vacío, para simular un cliente público; la prueba de rate limit envía varios POST. No use cuentas o datos de producción.

Referencias de implementación: [despliegue de Odoo 15](https://www.odoo.com/documentation/15.0/administration/on_premise/deploy.html), [proxy/cookies Nginx](https://nginx.org/en/docs/http/ngx_http_proxy_module.html), [limitación de solicitudes Nginx](https://nginx.org/en/docs/http/ngx_http_limit_req_module.html).

Validación local realizada antes de retirar el CAPTCHA: instalación y actualización de ambos módulos; 9 pruebas Odoo y 14 pruebas Python/HTTP aprobadas; `nginx -t`, configuración Compose y arranque con la configuración del repositorio aprobados. Las pruebas usaron una base desechable, no la base de producción.

Después de retirar el CAPTCHA, reinicie Odoo y actualice `web_drivers` con el procedimiento anterior para eliminar también las vistas de verificación de una base ya instalada.
