# Diagnóstico de Error: "No se pudo completar la solicitud" en Plataforma Educativa

**URL Afectada:** `https://plataformaeducativa.cenipa.gob.ve/*`  
**Plantilla de Error:** [config/nginx/errors/error.html](file:///home/cfuentesdev/Documentos/cenipa/config/nginx/errors/error.html)  
**Configuración Nginx:** [config/nginx/nginx.conf](file:///home/cfuentesdev/Documentos/cenipa/config/nginx/nginx.conf), [config/nginx/snippets/security.conf](file:///home/cfuentesdev/Documentos/cenipa/config/nginx/snippets/security.conf)

---

## 1. Naturaleza del Mensaje

El mensaje:
> **No se pudo completar la solicitud**  
> *Compruebe la dirección y sus permisos. Si ha realizado varios intentos, espere unos minutos antes de volver a intentar.*  
> *[Volver al inicio](https://plataformaeducativa.cenipa.gob.ve/)*

correspondía a la **página genérica de error de Nginx** (`error.html`) configurada para interceptar excepciones HTTP:

```nginx
# config/nginx/snippets/security.conf (Legacy)
error_page 400 403 404 405 413 429 500 502 503 504 /_errors/error.html;
```

Cualquier excepción HTTP generada por Nginx o reenviada por Odoo (como errores 500 de base de datos o 429 de rate limit) desplegaba esta misma pantalla genérica.

### Resolución Aplicada (Noviembre 2026)
1. **Desactivación de Intercepción en Proxy (`config/nginx/snippets/proxy.conf`):** `proxy_intercept_errors off;` para que las respuestas y errores de Odoo fluyan directamente al navegador sin ser enmascaradas.
2. **Retiro de `error_page` (`config/nginx/snippets/security.conf`):** Se eliminó la captura global de errores hacia `error.html`.
3. **Retiro de Rate Limiting (`config/nginx/nginx.conf`):** Se removieron las directivas `limit_req` en `/web/login`, `/web/signup` y `/web/session/authenticate` para evitar bloqueos por reintentos simultáneos o sesiones concurrentes.

---

## 2. Causas Principales y Diagnóstico

### Causa 1: Acceso al Backend Administrativo (`/web`) desde Internet (HTTP 403 Forbidden)
- **Mecanismo:** En `config/nginx/nginx.conf`, el dominio público `plataformaeducativa.cenipa.gob.ve` tiene bloqueado explícitamente el acceso al backend de Odoo:
  ```nginx
  map $host $cenipa_admin_network {
      default $cenipa_local_network;
      plataformaeducativa.cenipa.gob.ve 0;
  }
  ...
  location ~* ^/web(?:/)?$ {
      if ($cenipa_admin_network = 0) { return 403; }
      proxy_pass http://odoo;
  }
  ```
- **Escenario común:** 
  1. Un administrador o tutor ingresa a `https://plataformaeducativa.cenipa.gob.ve/web`.
  2. Un usuario con rol interno (`share = False`) inicia sesión en el formulario de login y Odoo intenta redirigirlo automáticamente a `/web`.
- **Solución:** 
  - Para administrar Odoo, acceder exclusivamente a través de la red local (LAN / VPN) apuntando a la IP local del servidor en el puerto `9069` (ejemplo: `http://192.168.X.X:9069/web`).
  - Los estudiantes y usuarios del portal deben acceder mediante las rutas públicas (`/slides`, `/my/home`, etc.).

---

### Causa 2: Límite de Tasa de Intentos Superado (HTTP 429 Too Many Requests)
- **Mecanismo:** En `config/nginx/nginx.conf`:
  ```nginx
  limit_req_zone $login_limit_key zone=authentication:10m rate=300r/m;
  limit_req_status 429;
  
  location ~* ^/web/(login|signup|reset_password)/?$ {
      limit_req zone=authentication burst=100 nodelay;
      proxy_pass http://odoo;
  }
  location ~* ^/web/session/authenticate/?$ {
      limit_req zone=authentication burst=100 nodelay;
      proxy_pass http://odoo;
  }
  ```
- **Escenario común:** 
  - Anteriormente, una tasa restrictiva (20r/m y burst 10) causaba que múltiples usuarios en la misma red NAT (instituciones, universidades, aulas de clases de diplomados) fueran bloqueados inmediatamente al registrarse o iniciar sesión simultáneamente.
  - Con la calibración a `300r/m` (5 peticiones/segundo sostenidas) y `burst=100 nodelay`, aulas enteras de 50 a 80 personas pueden registrarse e interactuar concurrentemente sin bloqueos, reteniendo la protección contra scripts y ataques volumétricos masivos de fuerza bruta.
  - Si el proxy frontal no está reenviando la IP real o falta agregar el proxy a `config/nginx/trusted-proxies.conf`, verificar que se incluya la subred en dicho archivo para que Nginx extraiga la IP real del cliente vía `X-Forwarded-For`.
- **Solución:** 
  - La ráfaga ampliada a 100 y tasa a 300r/m previene bloqueos en uso legítimo masivo.
  - Verificar que el proxy externo reenvíe correctamente `X-Forwarded-For`.

---

### Causa 3: Ruta Bloqueada o Recurso Inexistente (HTTP 404 Not Found)
- **Mecanismo:**
  - Rutas bloqueadas por endurecimiento: `/web/database`, `/xmlrpc`, `/jsonrpc`, archivos directos `.xml`.
  - Lecciones, diapositivas o cursos despublicados (`is_published = False`) o eliminados.
- **Solución:** Verificar que el enlace URL sea válido y que el contenido esté debidamente publicado en el curso.

---

### Causa 4: Subida de Archivos Supera el Límite (HTTP 413 Payload Too Large)
- **Mecanismo:** La directiva `client_max_body_size 25m;` en Nginx rechaza cualquier archivo adjunto o entregable de proyecto que supere los 25 MB.
- **Solución:** Comprimir el archivo (PDF, imagen, zip) para que pese menos de 25 MB antes de cargarlo.

---

### Causa 5: Caída o Timeout del Servicio Odoo (HTTP 502 / 504 / 500)
- **Mecanismo:** Si el contenedor Odoo se reinicia, agota el límite de memoria o tiene workers bloqueados.
- **Solución:** Verificar el estado de los contenedores Docker en el servidor host (`docker compose -f docker-compose.odoo.yaml ps`).

---
[Volver al Índice Principal](index.md)

