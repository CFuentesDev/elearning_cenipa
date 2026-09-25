# Plan de Implementación (SDD) - Corrección de Excepciones en Formulario de Proyectos CENIPA

## 1. Problema Identificado
Al guardar o enviar formularios de proyectos en `educativa.cenipa.gob.ve`, se presentan dos excepciones críticas:
1. `psycopg2.errors.UndefinedColumn: column "project_template_id" of relation "slide_project_deliverable" does not exist`:
   Al registrar o actualizar entregables (`slide.project.deliverable`), el ORM de Odoo intenta ejecutar un `UPDATE` de la columna `project_template_id` en la tabla física de entregables, la cual no existe físicamente en el esquema de PostgreSQL.
2. `odoo.exceptions.ValidationError: Revise el formato, la longitud y las opciones de los campos del formulario`:
   En `ProjectFormController._validate_form_data`, la validación falla silenciosamente ante:
   - Plantilla `template` no resuelta (`False`) al faltar asignación explícita en `project` o `channel`.
   - Valores booleanos `False` o `false` en celdas numéricas (`float`, `integer`), provocando `float('False') -> ValueError`.
   - Opciones de `selection` enviadas como cadenas de texto en lugar de IDs o viceversa.
   - Montos con coma decimal en campos monetarios nativos (`total_amount_current_year`).
   - Caracteres de salto de línea (`\n`, `\r`) en campos de texto libre censurados por `ord(c) < 32`.
   - Supresión ciega de la traza y mensaje real de error (`from None`), imposibilitando el diagnóstico al usuario y desarrollador.

---

## 2. Especificación Técnica de Solución

### A. Modelo `slide.project.deliverable` (`addons/custom_quiz_elearning/models/slide_project.py`)
- Reemplazar el campo `project_template_id = fields.Many2one(related='project_id.form_template_id', readonly=True)` por un campo computado en memoria con `store=False`:
  ```python
  project_template_id = fields.Many2one(
      'slide.project.form.template',
      string='Plantilla del Proyecto',
      compute='_compute_project_template_id',
      store=False
  )

  @api.depends('project_id.form_template_id', 'project_id.channel_id.project_template_id')
  def _compute_project_template_id(self):
      for rec in self:
          rec.project_template_id = (
              rec.project_id.form_template_id or 
              (rec.project_id.channel_id and rec.project_id.channel_id.project_template_id)
          )
  ```
- **Garantía:** Al ser computado no almacenado (`store=False`), el ORM de Odoo jamás generará sentencias SQL `UPDATE "slide_project_deliverable" SET "project_template_id"`.

### B. Controlador `ProjectFormController` (`addons/custom_quiz_elearning/controllers/project_form_controller.py`)
1. **Resolución Robusta de Plantilla:**
   ```python
   valid_templates = (project.form_template_id | project.channel_id.project_template_id)
   if not valid_templates:
       fallback_tmpl = request.env['slide.project.form.template'].sudo().search([], limit=1)
       if fallback_tmpl:
           valid_templates = fallback_tmpl
   ```
2. **Validación Tolerante y Segura en `check_value`:**
   - Detectar valores vacíos de forma exhaustiva: `if value in (None, False, '') or str(value).strip().lower() in ('false', 'null', 'undefined'): return`.
   - Para `float`, `integer`, `computed_sum_table`: limpiar espacios y reemplazar comas: `clean_val = str(value).replace(',', '.').strip()`. Validar números finitos.
   - Para `selection`: permitir tanto el ID numérico de la opción como el texto (`opt.name`).
   - Para `many2one`: permitir ID numérico válido > 0; ignorar si es 0 o falsy.
   - En campos de texto/char: permitir hasta 2000 caracteres en columnas compuestas para descripciones o direcciones.
3. **Manejo de Errores con Mensajes Específicos y Logging:**
   - Capturar la excepción con su mensaje exacto:
     ```python
     except (ValueError, TypeError, OverflowError) as e:
         _logger.warning("Error de validación en proyecto %s: %s", project.id, str(e), exc_info=True)
         err_msg = str(e).strip() if str(e).strip() else 'Revise el formato de los datos introducidos.'
         raise ValidationError(err_msg) from None
     ```

### C. Validador de Datos Web Drivers (`addons/web_drivers/validation.py`)
- En `validate_values`: permitir saltos de línea y tabuladores en strings:
  `any(ord(c) < 32 and c not in ('\n', '\r', '\t') for c in value)`.
- En `validate_model_values`: permitir coma decimal en campos `float`/`monetary`.

### D. Interfaz Frontend (`addons/custom_quiz_elearning/static/src/js/dynamic_project_form.js`)
- En el bloque `catch` de `saveFormData`: extraer el mensaje limpio de error (`error?.data?.message || error?.message?.message || error?.message || ...`) para evitar que se muestre el volcado JSON crudo al usuario en el alert.

---

## 3. Escenarios de Aceptación (BDD Given-When-Then)

### Escenario 1: Guardado de formulario sin columna física en BD
- **Given** un proyecto en un entorno donde `slide_project_deliverable` no tiene la columna física `project_template_id`.
- **When** el usuario hace clic en "Guardar Borrador" o "Enviar a Revisión".
- **Then** el entregable se procesa y persiste sin ejecutar sentencias SQL hacia `project_template_id`, finalizando con éxito.

### Escenario 2: Envío de tablas compuestas con celdas no llenadas o booleanas
- **Given** una tabla compuesta con celdas vacías (`false` o `null` en JSON).
- **When** se ejecuta la validación previa en el backend.
- **Then** `check_value` reconoce los valores vacíos sin intentar convertirlos en `float('False')`, permitiendo el guardado normal.

### Escenario 3: Mensajes de error claros y explicativos
- **Given** un formulario con un dato inválido (ejemplo: letras en un campo numérico).
- **When** se procesa la solicitud.
- **Then** el sistema retorna el mensaje exacto con el nombre del campo afectado, registrando la traza en los logs del servidor.
