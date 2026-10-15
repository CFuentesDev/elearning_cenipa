# Plan de Implementación (SDD) - Corrección de Envío de Proyectos en Blanco, Concurrencia y Búsqueda de Usuario en Producción

## 1. Diagnóstico del Problema y Causa Raíz

### Contexto
En el servidor de producción (`seminar-web-1`), los estudiantes reportan que al intentar enviar sus proyectos del Diplomado, los datos no se envían y el formulario queda en blanco. Simultáneamente, los registros del servidor exhiben tres fallas críticas continuas:
1. `ERROR main odoo.osv.expression: Non-stored field res.partner.user_id cannot be searched.`
2. `bad query: UPDATE "slide_project_form_value" ... could not serialize access due to concurrent update`
3. `bad query: UPDATE "cenipa_student_document" ... could not serialize access due to concurrent update` seguido de `psycopg2.errors.SerializationFailure: could not serialize access due to concurrent update` en `portal_student.py`.

### Causas Raíz Identificadas

1. **Omisión de Asignación de Esquema en OWL (`dynamic_project_form.js`):**
   - En el commit `3d8f8306c10d7017834d688c495b30cf8fb3b62b` se omitió la asignación `this.state.schema = result.schema || [];` dentro del método `loadSchema`.
   - Consecuencia: `this.state.schema` permanece como arreglo vacío `[]`. 
   - La vista OWL evalúa `t-if="state.schema.length === 0"` y oculta todos los campos del formulario, las pestañas y los botones de acción ("Guardar Datos", "Enviar a Revisión"), o envía payloads vacíos (`{}`) al backend.
   - Al recibir payloads vacíos, el backend crea registros por defecto vacíos en `slide.project.form.value`, resultando en que el proyecto se guarde y envíe completamente en blanco.

2. **Campo Computado No Almacenable sin Búsqueda (`res.partner.user_id` en `web_drivers`):**
   - En `addons/web_drivers/models/models.py`, `user_id` en `res.partner` se definió como `fields.Many2one("res.users", compute="_compute_user_id", store=False)` sin implementar el parámetro `search="_search_user_id"`.
   - Cuando las reglas de registro de Odoo, el portal o las vistas de `slide.channel.partner` evalúan filtros por usuario (`[('partner_id.user_id', ...)]` o `[('user_id', ...)]`), Odoo aborta la resolución con `Non-stored field res.partner.user_id cannot be searched.`, degradando las consultas y arrojando decenas de excepciones por segundo.

3. **Falta de Idempotencia / Bloqueo de Doble Clic y Fallas de Serialización:**
   - En `dynamic_project_form.js`, ni `submitForm` ni `submitDeliverable` verificaban `if (this.state.saving) return;` antes de disparar la primera promesa RPC.
   - En conexiones con latencia o ante doble clic del usuario, se disparaban dos llamadas paralelas concurrentes a `/project/form/submit`.
   - Dado que Odoo ejecuta transacciones en PostgreSQL bajo el nivel de aislamiento `REPEATABLE READ`, dos transacciones intentando actualizar el mismo registro de `slide_project_form_value` (o `cenipa_student_document` al actualizar perfil) colisionan con `SerializationFailure` (`could not serialize access due to concurrent update`), abortando el guardado y provocando fallas operativas.

---

## 2. Especificación Técnica de la Solución (Zero Drift)

### A. Frontend OWL: `addons/custom_quiz_elearning/static/src/js/dynamic_project_form.js`
1. **Restauración de Esquema Reactivo:**
   - En `loadSchema(targetPhaseId)`:
     ```javascript
     this.state.schema = result.schema || [];
     ```
     inmediatamente tras verificar que no hubo error en `result`.
2. **Protección Anti-Doble Clic / Concurrencia:**
   - Al inicio de `submitForm(ev)`:
     ```javascript
     if (this.state.saving) return;
     this.state.saving = true;
     ```
   - Al inicio de `submitDeliverable()`:
     ```javascript
     if (this.state.isReadonly || this.state.saving) return;
     this.state.saving = true;
     ```
3. **Paso Explícito de Fase:**
   - Enviar `phase_id: this.state.selectedPhaseId` en `/project/form/submit` para evitar inferencias erróneas en el servidor.
4. **Estados de Solo Lectura:**
   - Actualizar `isReadonly`:
     ```javascript
     this.state.isReadonly = ['delivered', 'approved'].includes(this.state.deliverableState);
     ```
5. **Ergonomía de Pestañas:**
   - En `setTab`: remover el diálogo `confirm()` innecesario al cambiar de pestaña dentro de la misma fase, ya que `this.state.values` se mantiene preservado en memoria del componente.

### B. Backend Controlador: `addons/custom_quiz_elearning/controllers/project_form_controller.py`
1. **Soporte de `phase_id` Explícito:**
   - Firma: `def submit_form_data(self, project_id, data, composite_data=None, phase_id=None):`
   - Si `phase_id` viene en la petición, obtener determinísticamente `phase = request.env['slide.project.phase'].sudo().browse(int(phase_id))`.
2. **Manejo Resiliente de Serialización (Retry Pattern):**
   - Envolver las operaciones de escritura en un bloque de reintento automático ante `psycopg2.errors.SerializationFailure` (hasta 3 intentos con `savepoint()`).

### C. Modelo de Datos: `addons/web_drivers/models/models.py`
1. **Implementación de Método de Búsqueda ORM:**
   - Modificar `ResPartner.user_id`:
     ```python
     user_id = fields.Many2one("res.users", compute="_compute_user_id", search="_search_user_id", store=False)

     def _search_user_id(self, operator, value):
         return [("user_ids", operator, value)]
     ```

### D. Formulario Estudiantil: `portal_student_templates.xml` y `portal_student.py`
1. **Protección de Doble Envío:**
   - Agregar `onsubmit` en la etiqueta `<form action="/my/student/update_profile" ...>` para deshabilitar el botón de envío y prevenir solicitudes duplicadas instantáneas.
2. **Reintentos en Guardado de Ficha:**
   - Envolver el guardado del perfil en `portal_student.py` con tolerancia y reintento ante `SerializationFailure`.

---

## 3. Escenarios de Aceptación (Given - When - Then)

### Escenario 1: Renderizado Completo del Formulario Dinámico
- **Given:** Un estudiante matriculado que accede al formulario de su proyecto en `/slides/...`.
- **When:** El componente OWL invoca `loadSchema()`.
- **Then:** `state.schema` se llena con los campos y columnas de la fase activa, las pestañas se generan correctamente, todos los inputs se vinculan a sus valores guardados y los botones de acción se muestran habilitados.

### Escenario 2: Envío Seguro de Datos y Entregable sin Concurrencia
- **Given:** Un estudiante completando el formulario de la fase actual.
- **When:** Hace clic en "Enviar a Revisión" o hace doble clic por lentitud de red.
- **Then:** La guardia de estado previene llamadas concurrentes simultáneas, los datos se guardan íntegros en `slide.project.form.value` y `slide.project.form.composite.row`, el entregable se genera con la información cargada y la fase se marca como `delivered`.

### Escenario 3: Búsquedas por `res.partner.user_id` sin Excepciones en Servidor
- **Given:** Consultas del sistema, reglas de seguridad de `slide.channel.partner` o vistas de participantes evaluando `partner_id.user_id` o `user_id`.
- **When:** El ORM de Odoo compila el dominio SQL en `odoo.osv.expression`.
- **Then:** `_search_user_id` resuelve la búsqueda a través del campo relación `user_ids`, devolviendo los registros correctos sin registrar ningún error de `Non-stored field res.partner.user_id cannot be searched`.

---

## 4. Plan de Ejecución de Tareas

- [ ] **Tarea 1: Corrección en `dynamic_project_form.js`:**
  - Restaurar `this.state.schema = result.schema || [];`.
  - Agregar guardias `if (this.state.saving) return;` en `submitForm` y `submitDeliverable`.
  - Pasar `phase_id` en las llamadas RPC.
  - Ajustar `isReadonly` para fases aprobadas y eliminar confirmación innecesaria en `setTab`.
- [ ] **Tarea 2: Corrección en `project_form_controller.py`:**
  - Aceptar `phase_id` en `/project/form/submit`.
  - Añadir retry transaccional ante `SerializationFailure`.
- [ ] **Tarea 3: Corrección en `web_drivers/models/models.py`:**
  - Agregar `search="_search_user_id"` y definir el método en `ResPartner`.
- [ ] **Tarea 4: Corrección en `portal_student_templates.xml` y `portal_student.py`:**
  - Añadir protección contra doble submit en el formulario de perfil estudiantil.
  - Añadir retry ante `SerializationFailure` en `portal_update_student_profile`.
- [ ] **Tarea 5: Verificación y Actualización de Documentación:**
  - Ejecutar verificación de sintaxis y pruebas locales.
  - Ejecutar `llm-wiki-maintainer` y registrar entrada atómica en `context/log.md`.
