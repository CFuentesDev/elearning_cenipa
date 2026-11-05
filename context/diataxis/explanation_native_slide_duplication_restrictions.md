---
title: "Restricciones Nativas de Duplicidad de Clases en eLearning (slide.slide)"
type: explanation
date: 2026-11-05
tags: [explanation, odoo, website_slides, slide_slide, elearning, validaciones]
status: active
---

# Restricciones Nativas de Duplicidad de Clases en eLearning (`slide.slide`)

## 1. Síntesis Ejecutiva

En el módulo nativo de **eLearning** de Odoo (`website_slides` y `website_slides_survey`), **NO existe ninguna restricción a nivel de Base de Datos (`_sql_constraints`) ni del ORM Python (`@api.constrains`)** que impida crear o duplicar dos clases (`slide.slide`) iguales dentro de un mismo curso (`slide.channel`).

Sin embargo, **SÍ existe una validación parcial únicamente en el cargador modal del Sitio Web (Frontend)** a través del endpoint `POST /slides/prepare_preview`, cuyo comportamiento varía según la versión de Odoo y el tipo de recurso:

| Capa / Punto de Entrada | ¿Impide títulos iguales (`name`)? | ¿Impide archivos locales iguales (`datas` / PDF / Imagen)? | ¿Impide la misma URL externa (YouTube / Google Drive / Vimeo)? |
| :--- | :---: | :---: | :---: |
| **Backend (`/web` -> Cursos -> Contenido)** | ❌ No | ❌ No | ❌ No (permite guardar y usar la acción *Duplicar*) |
| **Frontend Web Nativo Odoo 15.0 (`website_slides`)** | ❌ No | ❌ No | ✅ Nativamente bloquea YouTube / Google Docs con mismo `document_id` en el curso |
| **Frontend Web Nativo Odoo 18.0 (`website_slides`)** | ❌ No | ❌ No | ⚠️ Nativamente solo muestra aviso `alert-info` pero permite guardar |
| **Estado Actual CENIPA (`WebsiteSlidesCustom.prepare_preview`)** | ❌ No | ❌ No | ✅ **Siempre permitido (Sin bloqueo ni alerta):** sobreescrito en `custom_quiz_elearning` |

---

## 2. Esquema ORM y Restricciones SQL Nativas (`slide.slide`)

En `odoo/addons/website_slides/models/slide_slide.py` y `odoo/addons/website_slides_survey/models/slide_slide.py`, el modelo `slide.slide` define únicamente restricciones de integridad estructural (`CHECK`), sin ninguna cláusula `UNIQUE` sobre `(channel_id, name)`, `(channel_id, url)` o `(channel_id, document_id)`:

```python
# website_slides/models/slide_slide.py
class Slide(models.Model):
    _name = 'slide.slide'

    channel_id = fields.Many2one('slide.channel', string="Course", required=True, ondelete='cascade')
    name = fields.Char('Title', required=True, translate=True)
    url = fields.Char('Document URL')
    document_id = fields.Char('Document ID')  # Odoo 15.0 (en Odoo 18.0: youtube_id, google_drive_id, vimeo_id)

    _sql_constraints = [
        (
            'exclusion_html_content_and_url',
            "CHECK(html_content IS NULL OR url IS NULL)",
            "A slide is either filled with a document url or HTML content. Not both."
        ),
    ]

# website_slides_survey/models/slide_slide.py
class Slide(models.Model):
    _inherit = 'slide.slide'

    _sql_constraints = [
        (
            'check_survey_id',
            "CHECK(slide_type != 'certification' OR survey_id IS NOT NULL)",  # slide_category en Odoo 18
            "A slide of type 'certification' requires a certification."
        ),
        (
            'check_certification_preview',
            "CHECK(slide_type != 'certification' OR is_preview = False)",     # slide_category en Odoo 18
            "A slide of type certification cannot be previewed."
        ),
    ]
```

> **Nota sobre modelos auxiliares:** La única restricción `UNIQUE` cercana en `slide_slide.py` recae sobre `slide.slide.partner` (`unique(slide_id, partner_id)`) para evitar duplicar el progreso de un estudiante en la misma lección, y sobre `slide.tag` (`UNIQUE(name)`).

---

## 3. Flujo del Cargador Frontend y Contratos JSON-RPC (`/slides/prepare_preview`)

Cuando un instructor pulsa **"Subir contenido" / "Agregar contenido"** desde el portal web del curso (`/slides/<slug>`), el widget JavaScript consulta `POST /slides/prepare_preview` al pegar una URL externa antes de invocar `POST /slides/add_slide`.

```mermaid
sequenceDiagram
    participant UI as Modal Frontend (slides_upload.js / OWL)
    participant Ctrl as WebsiteSlides.prepare_preview
    participant ORM as slide.slide (PostgreSQL)

    UI->>Ctrl: POST /slides/prepare_preview {channel_id, url, [slide_category]}
    Ctrl->>ORM: Extrae document_id / youtube_id / google_drive_id / vimeo_id
    Ctrl->>ORM: search([('channel_id', '=', channel_id), ...])
    alt Odoo 15.0 y existe document_id en el curso
        ORM-->>Ctrl: existing_slide encontrado
        Ctrl-->>UI: {"error": "Este video ya existe en este canal en la siguiente diapositiva: <name>"}
        Note over UI: isValidUrl = false (BLOQUEA envío a /slides/add_slide)
    else Odoo 18.0 y existe video idéntico en el curso
        ORM-->>Ctrl: identical_video encontrado
        Ctrl-->>UI: {"name": "...", "info": "This video already exists in this channel..."}
        Note over UI: Muestra alert-info, pero isValidUrl = true (PERMITE guardar)
    else No existe duplicado de URL o se carga por Backend / Archivo Local
        Ctrl-->>UI: Metadatos de previsualización
        UI->>Ctrl: POST /slides/add_slide (crea registro sin validar duplicidad)
    end
```

### 3.1. Comportamiento en Odoo 15.0 (Base de `plataformaeducativa.cenipa.gob.ve`)

* **Controlador:** `WebsiteSlides.prepare_preview(self, **data)` en `website_slides/controllers/main.py`.
* **Widget JS:** `SlideUploadDialog._onChangeSlideUrl` y `_formValidate` en `website_slides/static/src/js/slides_upload.js`.

#### Ejemplo de Request JSON-RPC:
```json
{
  "jsonrpc": "2.0",
  "method": "call",
  "params": {
    "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
    "channel_id": 12
  }
}
```

#### Ejemplo de Response JSON-RPC (Bloqueo por `document_id` duplicado en Odoo 15.0):
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "error": "Este video ya existe en este canal en la siguiente diapositiva: Módulo 1 - Introducción"
  }
}
```
Al recibir `data.error`, `slides_upload.js` mantiene `this.isValidUrl = false`, por lo que `_formValidate()` (`return form[0].checkValidity() && this.isValidUrl;`) impide ejecutar `POST /slides/add_slide`.

### 3.2. Comportamiento en Odoo 18.0

* **Controlador:** `WebsiteSlides.prepare_preview(self, channel_id, slide_category, url=None)` en `website_slides/controllers/main.py`.
* **Componente OWL:** `SlideUploadCategory.onChangeUrl(url)` en `website_slides/static/src/js/public/components/slide_upload_dialog/slide_upload_category.js`.
* Solo inspecciona duplicados cuando `slide_category == 'video'` (comparando `youtube_id`, `google_drive_id` o `vimeo_id`), pero retorna la clave `info` en lugar de `error`:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "name": "Módulo 1 - Introducción",
    "image_url": "https://i.ytimg.com/vi/dQw4w9WgXcQ/hqdefault.jpg",
    "completion_time": 0.25,
    "info": "This video already exists in this channel on the following content: Módulo 1 - Introducción"
  }
}
```
El componente OWL renderiza una alerta `alert-info` no bloqueante y asigna `this.isValidUrl = true`, permitiendo publicar el contenido duplicado.

---

## 4. Casos Específicos para Links de YouTube y Casos Borde Conocidos

1. **Creación o Edición desde Backend (`/web` -> eLearning -> Cursos -> Contenido):**
   En `Slide._on_change_url()`, `Slide.create()` y `Slide.write()` (`website_slides/models/slide_slide.py`), Odoo únicamente invoca `_parse_document_url(url)` -> `_parse_youtube_document(document_id)` para obtener título, miniatura y duración desde la API de YouTube Data v3, pero **nunca ejecuta `Slide.search([('channel_id', '=', ...), ('document_id', '=', ...)])`**. Por ello, desde el backend (o usando *Acción -> Duplicar*) **siempre es posible registrar dos o más clases con el mismo link de YouTube**, incluso en Odoo 15.0.
2. **Bloqueo en Sitio Web (Odoo 15.0) vs Aviso No Bloqueante (Odoo 18.0):**
   - En **Odoo 15.0**, `WebsiteSlides.prepare_preview` extrae el `document_id` de YouTube mediante `Slide._find_document_data_from_url(url)` (soportando `youtube.com/watch?v=...`, `youtube.com/embed/...`, `youtube-nocookie.com` y `youtu.be/...`) y **sí bloquea** el formulario modal (`isValidUrl = false`) si halla otro `slide.slide` activo en ese `channel_id` con igual `document_id`.
   - En **Odoo 18.0**, `prepare_preview` compara `youtube_id` pero retorna `info` en lugar de `error`, mostrando un banner `alert-info` sin bloquear el guardado (`isValidUrl = true`).
3. **Casos borde donde incluso el modal web de Odoo 15.0 permite repetir un link de YouTube:**
   - **Lección previa archivada (`active = False`):** `Slide.search(...)` filtra por defecto `active = True`; si la lección original estaba archivada al momento de subir la nueva y posteriormente se desarchiva, ambas quedan activas en el curso.
   - **Lección previa con `document_id` vacío (`False`):** si la primera lección fue cargada por importación CSV/SQL o guardada por backend cuando la API Key de Google/YouTube falló (`_parse_youtube_document` devolvió `error`), `url` queda almacenado pero `document_id` permanece vacío, por lo que `prepare_preview` no detecta colisión.
4. **Archivos PDF, Infografías, Artículos y Quizzes:**
   Ni en Odoo 15.0 ni en Odoo 18.0 se calcula hash (`checksum`) ni se valida unicidad de `name` al subir PDFs/imágenes locales (`datas` / `binary_content`), artículos HTML o cuestionarios (`quiz`).
5. **Solución Activa en CENIPA (`custom_quiz_elearning`):**
   * En `addons/custom_quiz_elearning/controllers/main.py`, el método `WebsiteSlidesCustom.prepare_preview(self, channel_id=None, slide_category=None, url=None, **data)` sobreescribe `POST /slides/prepare_preview` para **permitir siempre reutilizar el mismo link de YouTube o URL externa** en múltiples lecciones de un mismo curso:
     * En **Odoo 15.0**, valida `Slide._find_document_data_from_url(url)` y ejecuta `Slide._parse_document_url(url, only_preview_fields=True)` omitiendo la búsqueda bloqueante de `existing_slide` por `(channel_id, document_id)`.
     * En **Odoo 18.0**, delega en `super().prepare_preview(...)` y elimina la clave `'info'` (`res.pop('info', None)`) para suprimir advertencias de duplicidad.
   * En `addons/custom_quiz_elearning/models/slide_slide.py` (`Slide`, `_slide_sort_key`, `_compute_is_locked_by_sequence`), el ordenamiento, el rastreo de video (`slide.video.interaction`), los intentos (`slide.quiz.attempt`), las notas (`slide.quiz.grade`) y la prelación secuencial operan estrictamente por `slide.slide.id`, manteniendo independencia total entre lecciones que comparten el mismo video.

---

## 🔗 Enlaces Cruzados
- [Índice del Wiki](../index.md)
- [Módulo Odoo: custom_quiz_elearning](modules/module_custom_quiz_elearning.md)
- [Modelo ORM: Slide](models/model_Slide.md)
- [Modelo ORM: SlideChannel](models/model_SlideChannel.md)
- [Controlador: WebsiteSlidesCustom](controllers/controller_websiteslidescustom.md)
- [Diagnóstico y Solución: TypeError NewId en Ordenamiento de Contenidos](../troubleshooting_newid_sort_error.md)
- [Diagnóstico y Corrección de Quizzes sin Calificación por Video Previo](../quiz_video_fix.md)
