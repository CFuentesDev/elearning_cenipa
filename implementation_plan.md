# Plan de Implementación (SDD) - Habilitación de Carga Repetida de Links de YouTube / URLs Externas en Cursos eLearning

## 1. Propósito, Contexto y Valor de Negocio

### 1.1. Objetivo y Causa Raíz
En la plataforma educativa de CENIPA (`plataformaeducativa.cenipa.gob.ve`, basada en Odoo 15.0 con compatibilidad hacia Odoo 18.0), cuando un instructor o administrador intenta subir desde el modal del Sitio Web (`/slides/<curso>` → *Subir / Agregar contenido* → *Video*) un enlace de YouTube (o documento externo de Google Drive) que ya fue utilizado en otra clase activa del mismo curso, el controlador nativo `WebsiteSlides.prepare_preview` (`odoo/addons/website_slides/controllers/main.py`) intercepta la petición `POST /slides/prepare_preview`, ejecuta:
```python
existing_slide = Slide.search([
    ('channel_id', '=', int(data['channel_id'])),
    ('document_id', '=', document_id)
], limit=1)
```
y retorna `{'error': _('This video already exists in this channel on the following slide: %s', existing_slide.name)}`. En consecuencia, el widget frontend (`slides_upload.js`) mantiene `this.isValidUrl = false` y **bloquea el botón de guardado**. En Odoo 18.0, el mismo endpoint devuelve `{'info': ...}` mostrando una alerta en pantalla.

El requerimiento institucional exige **eliminar por completo dicho bloqueo** para que el sistema **siempre permita cargar dos o más clases con el mismo link de YouTube (o URL externa) dentro de un mismo curso**, tanto desde el Sitio Web como desde el Backend administrativo.

### 1.2. Alcance Funcional
* **Incluye (In Scope):**
  * Sobreescritura del endpoint `POST /slides/prepare_preview` en `WebsiteSlidesCustom` (`addons/custom_quiz_elearning/controllers/main.py`).
  * Eliminación del chequeo bloqueante de `existing_slide` por `(channel_id, document_id)` en Odoo 15.0 y supresión del aviso de duplicidad `info` en Odoo 18.0.
  * Conservación íntegra de la validación de formato de URL y extracción de metadatos (título, descripción, miniatura y duración) desde la API de YouTube / Google Drive / Vimeo.
  * Pruebas automatizadas unitarias y de controlador (`tests/test_slide_prepare_preview.py` y `addons/custom_quiz_elearning/tests/test_slide_duplicate_youtube.py`).
  * Actualización del grafo documental en `/context`.
* **Fuera de Alcance (Out of Scope):**
  * Modificación de plantillas QWeb o archivos JavaScript nativos de `website_slides` (no es necesario tocar JS porque `slides_upload.js` y `slide_upload_category.js` habilitan automáticamente `isValidUrl = true` cuando el JSON de `/slides/prepare_preview` no contiene `error`).
  * Alteración de esquemas de tablas PostgreSQL.

### 1.3. Dependencias
* Módulo `website_slides` (nativo Odoo 15.0 / Odoo 18.0).
* Módulo `custom_quiz_elearning` (`addons/custom_quiz_elearning`).

---

## 2. Especificación de Modelos de Datos y Persistencia

* **Modelo `slide.slide` (`website_slides` / `custom_quiz_elearning`):**
  * **Sin cambios de esquema ni `_sql_constraints`:** Se mantiene sin restricción `UNIQUE` sobre `(channel_id, document_id)` ni `(channel_id, url)`, permitiendo múltiples registros activos con el mismo recurso de video en un mismo `channel_id`.
  * **Trazabilidad independiente por `slide_id`:** Los modelos relacionados `slide.slide.partner` (`unique(slide_id, partner_id)`), `slide.video.interaction` (`slide_id`), `slide.quiz.attempt` (`slide_id`) y `slide.quiz.grade` (`slide_id`), así como el cómputo de prelación `Slide._compute_is_locked_by_sequence`, operan estrictamente por la clave primaria `slide.slide.id`, garantizando independencia total entre dos clases que compartan el mismo link de YouTube.

---

## 3. Contratos de Interfaz y API JSON-RPC

### Endpoint: `POST /slides/prepare_preview` (y `/slides/prepare_preview/`)
* **Clase y Método:** `WebsiteSlidesCustom.prepare_preview(self, channel_id=None, slide_category=None, url=None, **data)` en `addons/custom_quiz_elearning/controllers/main.py`.
* **Decorador:** `@http.route(['/slides/prepare_preview'], type='json', auth='user', methods=['POST'], website=True)`
* **Compatibilidad Dual de Firma:**
  * **Odoo 15.0 (`slides_upload.js`):** envía `params = {"url": "<youtube_url>", "channel_id": 12}`. Se resuelve vía `Slide._find_document_data_from_url(url)` y `Slide._parse_document_url(url, only_preview_fields=True)` **omitiendo** cualquier búsqueda de `existing_slide` en el canal.
  * **Odoo 18.0 (`slide_upload_category.js`):** envía `params = {"url": "<youtube_url>", "slide_category": "video", "channel_id": 12}`. Delega en `super(WebsiteSlidesCustom, self).prepare_preview(channel_id, slide_category, url=url)` y elimina la llave `info` del diccionario resultante (`res.pop('info', None)`) para no emitir advertencias de duplicidad ni bloqueos.

#### Payload JSON-RPC de Solicitud (Request):
```json
{
  "jsonrpc": "2.0",
  "method": "call",
  "params": {
    "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
    "channel_id": 12
  },
  "id": 1
}
```

#### Payload JSON-RPC de Éxito (Response 200 - Incluso cuando el link ya existe en otra clase del curso):
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "slide_type": "video",
    "document_id": "dQw4w9WgXcQ",
    "completion_time": 0.05888888888888889,
    "url_src": "https://i.ytimg.com/vi/dQw4w9WgXcQ/hqdefault.jpg",
    "title": "Clase Magistral - Introducción a la Acuicultura",
    "description": "Descripción oficial del video..."
  }
}
```

#### Payload JSON-RPC de Error (Response 200 con clave `error` - Solo ante URL inválida o inaccesible):
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "error": "Please enter valid youtube or google doc url"
  }
}
```

---

## 4. Especificación de UI/UX y Ergonomía

* **Modal Web de Carga (`website_slides`):**
  * Al pegar en el campo *URL del documento / Enlace del video* un link de YouTube ya presente en una o más lecciones del mismo curso:
    1. No se renderiza ninguna alerta de error (`alert-danger`) ni advertencia de duplicidad (`alert-info`).
    2. Se precargan automáticamente la miniatura, el título sugerido (editable por el instructor para diferenciar las clases), la descripción y la duración en minutos.
    3. El estado interno del widget queda en `isValidUrl = true` y `can_submit_form = true`, habilitando de inmediato los botones **Guardar** y **Guardar y publicar**.
* **Formulario Backend (`/web`):**
  * Continúa permitiendo crear, editar y duplicar libremente registros `slide.slide` con el mismo `url` / `document_id`.

---

## 5. Escenarios de Comportamiento y Aceptación (Given - When - Then)

```gherkin
Escenario 1: Carga exitosa desde el Sitio Web de un link de YouTube ya existente en el mismo curso
  DADO QUE el curso con ID 12 ya contiene una clase activa con el link "https://www.youtube.com/watch?v=dQw4w9WgXcQ" (document_id = "dQw4w9WgXcQ")
  CUANDO un instructor autenticado pega el mismo link (o su equivalente "https://youtu.be/dQw4w9WgXcQ") en el modal web de carga de ese mismo curso
  ENTONCES POST /slides/prepare_preview responde sin clave "error" ni "info", retorna los metadatos del video y permite guardar y publicar la segunda clase exitosamente.

Escenario 2: Rechazo de URL con formato inválido o dominio no soportado
  DADO QUE un instructor abre el modal web de carga de video en un curso
  CUANDO introduce una URL no válida (ej. "https://dominio-invalido.org/archivo.txt")
  ENTONCES POST /slides/prepare_preview retorna {"error": "..."} y el formulario impide el envío hasta corregir el enlace.

Escenario 3: URL vacía o nula en previsualización
  DADO QUE el cliente envía una petición a POST /slides/prepare_preview con url vacía ("") o None
  CUANDO el controlador procesa la solicitud
  ENTONCES retorna un objeto JSON vacío {} de forma segura sin lanzar KeyError ni excepciones 500.

Escenario 4: Compatibilidad con entorno Odoo 18.0
  DADO QUE el módulo se ejecuta sobre Odoo 18.0 donde prepare_preview recibe (channel_id, slide_category, url)
  CUANDO se previsualiza un video de YouTube ya registrado en el mismo canal
  ENTONCES el controlador retorna los metadatos limpios sin clave "error" ni aviso "info", permitiendo la publicación inmediata.
```

---

## 6. Lista de Verificación de Cumplimiento (Definition of Done - DoD)

- [x] Redactar especificación técnica SDD en `implementation_plan.md`.
- [x] Implementar `WebsiteSlidesCustom.prepare_preview` en `addons/custom_quiz_elearning/controllers/main.py`.
- [x] Agregar pruebas unitarias en `tests/test_slide_prepare_preview.py` y prueba de integración Odoo en `addons/custom_quiz_elearning/tests/test_slide_duplicate_youtube.py`.
- [x] Ejecutar suite de pruebas Python (`python3 -m unittest discover -s tests -v`) y validar sintaxis Python.
- [x] Actualizar el Wiki `/context` ejecutando `extract_odoo_module.py`, `generate_hierarchical_module_tree.py`, actualizando `explanation_native_slide_duplication_restrictions.md`, auditando con `lint_wiki.py` y registrando atómicamente en `context/log.md` con `append_log.py`.
