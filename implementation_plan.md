# Plan de Implementación (SDD) - Resolución de CacheMiss en `slide.project.form.template.phase_ids`

## 1. Problema Identificado y Causa Raíz

Al renderizar la vista web del proyecto o acceder a sus fases y esquemas, Odoo arroja la siguiente excepción:
```text
Traceback (most recent call last):
  File "/usr/lib/python3/dist-packages/odoo/api.py", line 899, in get
    return field_cache[record._ids[0]]
KeyError: 2

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "/usr/lib/python3/dist-packages/odoo/fields.py", line 1083, in __get__
    value = env.cache.get(record, self)
  File "/usr/lib/python3/dist-packages/odoo/api.py", line 902, in get
    raise CacheMiss(record, field)
odoo.exceptions.CacheMiss: 'slide.project.form.template(2,).phase_ids'
```

### Causa Raíz
1. **Referencia Huérfana (Ghost Record):**
   - Un registro en `slide.channel` o en `slide.project` almacena `project_template_id = 2` o `form_template_id = 2`.
   - Sin embargo, la plantilla con ID `2` fue eliminada de la tabla `slide_project_form_template` (por ejemplo, durante la regeneración de plantillas o ejecuciones de pruebas donde se ejecutó `unlink()`).
2. **Evaluación de Veracidad Booleana en Recordsets de Odoo:**
   - En Python, expresiones como `template = project.form_template_id or channel.project_template_id` evalúan `bool(recordset)` basándose únicamente en `len(recordset) > 0`.
   - Aunque el registro físico ya no exista en la base de datos PostgreSQL, `project.form_template_id` contiene el ID `2` en memoria, por lo que Python lo considera `True`.
3. **Disparo de `CacheMiss`:**
   - Al intentar acceder a campos relacionales como `template.phase_ids` (en QWeb o en el controlador backend), el ORM busca la clave `2` en caché, falla (`KeyError: 2`), intenta consultar PostgreSQL (`_fetch_field`), no obtiene ninguna fila, y al no poder poblar la caché para el ID `2`, dispara fatalmente `CacheMiss(record, field)`.

---

## 2. Especificación Técnica de Solución

### A. Validación Defensiva con `.exists()` en Python y Controladores
- Reemplazar todas las asignaciones directas de plantilla por evaluaciones seguras utilizando `.exists()`:
  ```python
  template = (
      project.form_template_id.exists() or 
      project.channel_id.project_template_id.exists() or 
      request.env['slide.project.form.template'].sudo().search([], limit=1)
  )
  ```
- Si `project.form_template_id` o `project.channel_id.project_template_id` apuntaban a un ID huérfano, auto-reparar el registro asignándole la plantilla activa válida.

### B. Blindaje en Vistas QWeb y Reportes
- En `views/website_slides_project.xml`:
  - Evaluar `project.form_template_id.exists() or channel.sudo().project_template_id.exists() or env['slide.project.form.template'].sudo().search([], limit=1)`.
  - Asegurar que `t-foreach="tmpl.phase_ids"` solo se ejecute si `tmpl` existe.
- En `reports/slide_project_report.xml`:
  - Aplicar `doc.form_template_id.exists() or doc.channel_id.project_template_id.exists()`.

### C. Integridad Referencial ORM (`ondelete='set null'`)
- En `models/slide_project.py` y `models/slide_slide.py`:
  - Declarar explícitamente `ondelete='set null'` en `form_template_id` y `project_template_id` para evitar IDs huérfanos a nivel de base de datos.

### D. Consulta de Saneamiento SQL en PostgreSQL
- Proveer los scripts de actualización para limpiar inmediatamente las claves foráneas huérfanas en la base de datos viva.

---

## 3. Escenarios de Aceptación (BDD Given-When-Then)

### Escenario 1: Navegación en Proyecto con Plantilla Eliminada
- **Given** un proyecto o curso cuyo `form_template_id` o `project_template_id` apunta a un ID inexistente (`2`).
- **When** el estudiante o tutor accede a la pestaña de fases del proyecto en la web o consulta `/project/form/schema`.
- **Then** el sistema detecta que el registro no existe mediante `.exists()`.
- **And** recurre de forma transparente a la plantilla oficial activa sin lanzar `CacheMiss`.
- **And** auto-sana el campo en la base de datos asignando el ID de la plantilla válida.

### Escenario 2: Renderizado QWeb Seguro
- **Given** una plantilla eliminada o no asignada.
- **When** se evalúa la plantilla QWeb `course_project_phases`.
- **Then** `tmpl` se resuelve de manera segura y no se itera sobre un recordset huérfano.

---

## 4. Tareas de Ejecución Directa
- [ ] Modificar `addons/custom_quiz_elearning/controllers/project_form_controller.py` con resolución `.exists()` y fallback auto-sanador.
- [ ] Modificar `addons/custom_quiz_elearning/models/slide_project.py` con `.exists()` y `ondelete='set null'`.
- [ ] Modificar `addons/custom_quiz_elearning/models/slide_slide.py` con `ondelete='set null'`.
- [ ] Modificar `addons/custom_quiz_elearning/views/website_slides_project.xml` y `reports/slide_project_report.xml`.
- [ ] Validar sintaxis con `py_compile`.
- [ ] Actualizar documentación y grafo Diátaxis con `generate_hierarchical_module_tree.py` y `append_log.py`.

---

## 5. Aislamiento y Reglas de Seguridad Multi-Estado para Tutores y Proyectos (`slide.project`)

### A. Diagnóstico de la Problemática
Actualmente, los tutores regionales (`custom_quiz_elearning.group_gestion_participantes_tutor`) y coordinadores regionales (`group_gestion_participantes_regional`) pueden acceder a la lista general de proyectos (`slide.project`) en el backend de Odoo. Sin embargo, no existen registros `ir.rule` configurados para `slide.project` ni para `slide.project.deliverable` en `security/security.xml`. Como resultado, los tutores de un estado específico (ej. Sucre o Falcón) visualizan los proyectos de todos los estados del país sin restricción territorial.

### B. Especificación de Reglas de Seguridad (`ir.rule`)
1. **Regla `rule_slide_project_tutor` (`slide.project`):**
   - **Grupo:** `custom_quiz_elearning.group_gestion_participantes_tutor`
   - **Permisos:** Read=1, Write=1, Create=1, Unlink=0
   - **Dominio:**
     ```python
     ['|', '|',
      ('state_id', 'in', (user.custom_state_id | user.secondary_state_ids | user.tutor_state_ids).ids),
      ('leader_state_id', 'in', (user.custom_state_id | user.secondary_state_ids | user.tutor_state_ids).ids),
      ('tutor_ids', 'in', [user.id])]
     ```
2. **Regla `rule_slide_project_regional` (`slide.project`):**
   - **Grupo:** `custom_quiz_elearning.group_gestion_participantes_regional`
   - **Permisos:** Read=1, Write=1, Create=1, Unlink=0
   - **Dominio:**
     ```python
     ['|',
      ('state_id', 'in', (user.custom_state_id | user.secondary_state_ids | user.tutor_state_ids).ids),
      ('leader_state_id', 'in', (user.custom_state_id | user.secondary_state_ids | user.tutor_state_ids).ids)]
     ```
3. **Regla `rule_slide_project_admin` (`slide.project`):**
   - **Grupo:** `custom_quiz_elearning.group_gestion_participantes_admin`
   - **Permisos:** Read=1, Write=1, Create=1, Unlink=1
   - **Dominio:** `[(1, '=', 1)]`

4. **Reglas para Entregables (`slide.project.deliverable`):**
   - **Tutor:**
     ```python
     ['|', '|',
      ('project_id.state_id', 'in', (user.custom_state_id | user.secondary_state_ids | user.tutor_state_ids).ids),
      ('project_id.leader_state_id', 'in', (user.custom_state_id | user.secondary_state_ids | user.tutor_state_ids).ids),
      ('project_id.tutor_ids', 'in', [user.id])]
     ```
   - **Regional:**
     ```python
     ['|',
      ('project_id.state_id', 'in', (user.custom_state_id | user.secondary_state_ids | user.tutor_state_ids).ids),
      ('project_id.leader_state_id', 'in', (user.custom_state_id | user.secondary_state_ids | user.tutor_state_ids).ids)]
     ```
   - **Admin:** `[(1, '=', 1)]`

### C. Vista de Búsqueda y Filtros (`gestion_proyectos_views.xml`)
- Incorporar `view_slide_project_search` en `gestion_proyectos_views.xml`:
  - Búsqueda por Nombre, Líder, Estado y Curso.
  - Filtros rápidos: "Mis Proyectos Asignados", "Con Entregables Pendientes".
  - Agrupación por: Estado (`state_id`), Curso (`channel_id`), Fase (`phase_id`).

### D. Escenarios de Aceptación (Given - When - Then)
- **Given:** Un usuario con rol Tutor y estados asignados `[Sucre]`.
- **When:** Ingresa a "Gestión de Participantes" > "Proyectos".
- **Then:** Odoo únicamente lista proyectos cuyo `state_id` o `leader_state_id` pertenezca al estado Sucre (o donde esté explícitamente asignado en `tutor_ids`), bloqueando completamente la visibilidad de proyectos de otros estados (Zulia, Falcón, Miranda, etc.).

---

## 6. Ergonomía de Revisión de Fases y Entregables del Tutor (`slide.project.deliverable`)

### A. Diagnóstico de la Problemática
1. **Acceso indebido a definiciones de campos:** En la pestaña "Revisión Campo por Campo" y "Tablas Dinámicas", la columna "Pregunta" / "Tabla" (`field_id`) es un `Many2one` que por defecto genera un enlace hipertexto interactivo, permitiendo al evaluador hacer clic y abrir/modificar la configuración estructural de la plantilla del proyecto (`slide.project.form.field`).
2. **Truncamiento de respuestas extensas:** El campo computado `display_value` fue definido originalmente como `fields.Char`, lo que fuerza al cliente web de Odoo (OWL) a truncar el contenido en una sola línea con puntos suspensivos (`...`), obligando al tutor a pasar el cursor por encima para ver un tooltip emergente incómodo.
3. **Botón 'Agregar línea' innecesario:** En relaciones `Many2many`, Odoo despliega el botón de creación/vinculación de líneas si no se restringe mediante `create="false"` y `options="{'no_create': True}"`.

### B. Especificación de Cambios Técnicos
1. **Modelos (`slide_project_form.py`):**
   - En `SlideProjectFormValue`:
     - Modificar `display_value = fields.Text(string='Respuesta', compute='_compute_display_value')`
   - En `SlideProjectFormCompositeRow`:
     - Modificar `display_value = fields.Text(string='Resumen de Fila', compute='_compute_display_value')`
2. **Vistas (`gestion_proyectos_views.xml`):**
   - En `<field name="field_id">`:
     - Agregar `options="{'no_open': True, 'no_create': True, 'no_create_edit': True}"` para que se renderice como texto estático sin enlace ni apertura de formulario.
   - En `<field name="display_value">`:
     - Agregar `widget="text"`, `class="text-wrap text-break"` y estilos de envoltura de texto para que las respuestas de múltiples párrafos se lean de forma completa y fluida.
   - En `<tree>` de `form_value_ids` y `composite_row_ids`:
     - Configurar `create="false" delete="false"` y añadir en el campo contenedor `options="{'no_create': True, 'no_open': True}"` para eliminar por completo el botón "Agregar línea".

### C. Escenarios de Aceptación (Given - When - Then)
- **Given:** Un tutor revisando un entregable de proyecto con respuestas de texto de más de 200 caracteres.
- **When:** Visualiza la pestaña "Revisión Campo por Campo".
- **Then:**
  1. El campo "Pregunta" es texto plano de sólo lectura y no permite hacer clic ni abrir la configuración del campo.
  2. La respuesta del estudiante se despliega en su totalidad con salto de línea natural y legible sin truncamiento con puntos suspensivos.
  3. No aparece la opción "Agregar línea" al final de la tabla.

