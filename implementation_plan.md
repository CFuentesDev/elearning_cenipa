# Plan de Implementación (SDD) - Ampliación de Límites de Peticiones y Calibración de Rate Limiting (CENIPA)

## 1. Visión General y Diagnóstico del Problema

### Contexto
Los usuarios de la plataforma educativa (`plataformaeducativa.cenipa.gob.ve`) están experimentando bloqueos con el mensaje de error:
> *"No se pudo completar la solicitud. Compruebe la dirección y sus permisos. Si ha realizado varios intentos, espere unos minutos antes de volver a intentar."*

### Causa Raíz
1. **Configuración de Rate Limiting en Nginx (`config/nginx/nginx.conf`):**
   - Actualmente, la directiva `limit_req_zone` para autenticación está fijada en:
     ```nginx
     limit_req_zone $login_limit_key zone=authentication:10m rate=20r/m;
     ```
   - Y en las ubicaciones de autenticación (`/web/login`, `/web/signup`, `/web/reset_password`, `/web/session/authenticate`):
     ```nginx
     limit_req zone=authentication burst=10 nodelay;
     ```
2. **Impacto en Redes Compartidas y Aulas:**
   - En instituciones públicas, universidades, ministerios y salas de informática donde se imparten los diplomados y talleres de CENIPA, decenas o cientos de usuarios navegan bajo una **misma dirección IP pública (NAT)** o proxy institucional.
   - Con `burst=10` y `rate=20r/m` (1 petición cada 3 segundos sostenida):
     - Al iniciar una clase o registro grupal, más de 10 peticiones simultáneas consumen la ráfaga (*burst*) en segundos.
     - La 11ª petición recibe inmediatamente un código HTTP **429 Too Many Requests**.
     - Nginx intercepta el código 429 y despliega la página de error genérica `/_errors/error.html`, bloqueando a usuarios legítimos.
   - De igual manera, usuarios individuales con múltiples pestañas abiertas, validaciones recurrentes o lentitud de red sufrían bloqueos al reintentar.

---

## 2. Especificación Técnica de Calibración

### A. Modificación en Nginx (`config/nginx/nginx.conf`)
- **Zona de Memoria:** `zone=authentication:10m` (Se mantiene; 10 MB almacena ~160,000 estados de IP binarias en RAM).
- **Tasa Sostenida (`rate`):**
  - Valor anterior: `20r/m` (1 petición cada 3 segundos).
  - **Nuevo valor calibrado:** `300r/m` (equivalente a 5 peticiones por segundo sostenidas por IP).
  - Multiplica por 15x la capacidad de procesamiento continuo por dirección IP.
- **Ráfaga Permitida (`burst`):**
  - Valor anterior: `burst=10 nodelay`.
  - **Nuevo valor calibrado:** `burst=100 nodelay`.
  - Permite hasta **100 peticiones POST instantáneas** sin encolamiento ni demoras añadidas (*nodelay*), permitiendo que auditorios y laboratorios completos de estudiantes envíen registros e inicios de sesión de forma concurrente sin bloqueo.
- **Rutas Protegidas:**
  - `location ~* ^/web/(login|signup|reset_password)/?$`
  - `location ~* ^/web/session/authenticate/?$`

### B. Sincronización de Pruebas Unitarias e Integración (`tests/test_security_http.py`)
- En `test_z_authentication_rate_limit`:
  - Se eleva el bucle de prueba a 115 peticiones POST (superando el umbral de `burst=100`) para verificar que el mecanismo de defensa contra ataques masivos de fuerza bruta / DoS siga activo y responda con 429 una vez rebasado el nuevo límite.

### C. Actualización de Documentación Oficial (`README.md` y `/context`)
- **`README.md`:** Actualizar la fila 5 de la tabla de seguridad ("Fuerza bruta") a la nueva calibración: `300 POST/minuto por IP con ráfaga inicial de 100 sin retardo (nodelay), respuesta 429`.
- **`context/troubleshooting_nginx_solicitud_no_disponible.md`:** Actualizar la sección *Causa 2: Límite de Tasa de Intentos Superado* con los nuevos parámetros y la justificación técnica de soporte para redes NAT/institucionales.

---

## 3. Escenarios de Aceptación (Given - When - Then)

### Escenario 1: Envío Concurrente en Red Compartida (Happy Path)
- **Given:** Un grupo de 50 usuarios o estudiantes compartiendo la misma dirección IP pública (red NAT/universitaria).
- **When:** Todos los usuarios envían formularios de inicio de sesión (`/web/login`) o registro rápido (`/web/signup`) simultáneamente (consumiendo 50 tokens de ráfaga).
- **Then:** Nginx procesa y redirige el 100% de las solicitudes al backend de Odoo sin generar ningún error HTTP 429.

### Escenario 2: Protección contra Ataques Volumétricos de Fuerza Bruta
- **Given:** Un script automatizado enviando más de 100 peticiones POST por segundo desde una misma dirección IP hacia `/web/login`.
- **When:** El número de solicitudes supera la ráfaga de 100 peticiones.
- **Then:** Nginx responde con HTTP 429 Too Many Requests para las peticiones excedentes, protegiendo los recursos y workers de Odoo.

### Escenario 3: Recuperación Dinámica de Cuota
- **Given:** Una IP que agotó su ráfaga disponible.
- **When:** Transcurre 1 segundo sin tráfico excesivo.
- **Then:** Nginx repone 5 peticiones (tasa de 300r/m), permitiendo que nuevas peticiones legítimas se procesen fluidamente.

---

## 4. Plan de Tareas de Ejecución

- [x] **Paso 1: Lectura y Análisis de Contexto:** Revisión de `/context/index.md` y `context/troubleshooting_nginx_solicitud_no_disponible.md`.
- [x] **Paso 2: Especificación SDD:** Redacción de `implementation_plan.md`.
- [ ] **Paso 3: Modificación de Código y Configuración:**
  - [ ] Actualizar directivas en `config/nginx/nginx.conf` (`rate=300r/m`, `burst=100 nodelay`).
  - [ ] Actualizar prueba `test_z_authentication_rate_limit` en `tests/test_security_http.py`.
  - [ ] Actualizar documentación técnica en `README.md`.
  - [ ] Actualizar guía en `context/troubleshooting_nginx_solicitud_no_disponible.md`.
- [ ] **Paso 4: Verificación y Actualización de Wiki:**
  - [ ] Validar sintaxis y ejecutar pruebas unitarias.
  - [ ] Ejecutar linting y registrar entrada atómica en `context/log.md` mediante `append_log.py`.
