# Plan de Implementación (SDD) - Captura y Persistencia de Inputs y Seleccionables en Formulario Dinámico

## 1. Problema Identificado
Al completar el formulario de un proyecto (Fase I: Datos Generales) y pulsar "Guardar Datos" o "Enviar a Revisión":
- Los datos de las tablas dinámicas (ej: *Objetivos Específicos del Proyecto*) se guardan y envían correctamente.
- Sin embargo, los inputs simples (`char`, `text`, `integer`, `float`) y seleccionables (`selection` como *Sector* y *Sub-sector*) no se persisten en el servidor, apareciendo como `(Sin Respuesta)` o `0` tanto en el formulario como en el panel de evaluación del tutor (`slide.project.deliverable`).

### Causa Raíz
1. **Falta de enlace de eventos en la plantilla OWL (`DynamicProjectForm.template`):**
   - Los campos simples (`char`, `text`, `integer`, `float`, `selection`) dependían de `t-model="state.values[field.id]"`.
   - En OWL 2 dentro de bucles `t-foreach`, `t-model` con expresiones indexadas dinámicas (`[field.id]`) no actualiza reactivamente el objeto `state.values`, dejando las claves con valor `undefined` o vacías.
   - Anteriormente se intentó usar `onSimpleSelectionChange`, pero los métodos fueron añadidos erróneamente en la clase `NativeProjectData` en lugar de `DynamicProjectForm`, lo que produjo un `TypeError` y derivó en su reversión.
2. **Ausencia de inicialización de claves en `state.values`:**
   - Si un campo no tenía registro previo en `slide.project.form.value`, `result.values` no incluía la clave `field.id`.
   - El payload `JSON.parse(JSON.stringify(this.state.values))` se enviaba sin dichas claves al backend.
3. **Discrepancia entre `submitForm` y `submitDeliverable`:**
   - `submitDeliverable` no ejecutaba el cálculo de columnas computadas (`computed_sum_table`, sumas horizontales) que sí realizaba `submitForm`.

---

## 2. Especificación Técnica de Solución

### A. Componente OWL Frontend (`addons/custom_quiz_elearning/static/src/js/dynamic_project_form.js`)

1. **Método `onSimpleFieldChange(ev, fieldId)` en `DynamicProjectForm`:**
   ```javascript
   onSimpleFieldChange(ev, fieldId) {
       const val = ev.target.value;
       this.state.values[fieldId] = val;
       this.markDirty();
   }
   ```
2. **Centralización de Preparación de Payloads (`_preparePayloads`):**
   - Unificar en un único método `_preparePayloads()` la serialización de `dataPayload` y `compositePayload`, calculando:
     - `computed_sum_table` verticales.
     - `computed_sum_horizontal` y `computed_multiply` en filas de tablas compuestas.
   - Utilizar `this._preparePayloads()` tanto en `submitForm` como en `submitDeliverable`.
3. **Inicialización Reactiva en `loadSchema`:**
   - Garantizar que todo campo no compuesto de `state.schema` tenga su clave definida en `state.values`:
     - `0` para enteros y flotantes.
     - `''` para `char`, `text` y `selection`.
   - Normalizar valores booleanos `false` devueltos por el backend para que sean cadenas vacías `''`.
4. **Vinculación Explícita en `DynamicProjectForm.template`:**
   - **Char:** `t-att-value="state.values[field.id] !== undefined ? state.values[field.id] : ''"`, `t-on-input="(ev) => this.onSimpleFieldChange(ev, field.id)"`.
   - **Text:** `t-att-value="state.values[field.id] !== undefined ? state.values[field.id] : ''"`, `t-on-input="(ev) => this.onSimpleFieldChange(ev, field.id)"`, `<t t-esc="state.values[field.id] !== undefined ? state.values[field.id] : ''"/>`.
   - **Integer/Float:** `t-att-value="state.values[field.id] !== undefined ? state.values[field.id] : ''"`, `t-on-input="(ev) => this.onSimpleFieldChange(ev, field.id)"`.
   - **Selection:** `t-att-value="state.values[field.id] !== undefined ? state.values[field.id] : ''"`, `t-on-change="(ev) => this.onSimpleFieldChange(ev, field.id)"`, y en `<option>`: `t-att-selected="state.values[field.id] == opt.id ? 'selected' : undefined"`.
5. **Incremento de `CACHE_BUST_ID`:**
   - Actualizar el identificador de versión en cabecera del script para invalidar la memoria caché del navegador.

### B. Controlador Backend (`addons/custom_quiz_elearning/controllers/project_form_controller.py`)

1. **Sanitización de Valores en `get_form_schema`:**
   - Evitar que `values` contenga `False` o `None`:
     - `char`: `val.value_char or ''`
     - `text`: `val.value_text or ''`
     - `integer`: `val.value_integer if val.value_integer is not False else 0`
     - `float`: `val.value_float if val.value_float is not False else 0.0`
     - `selection`: `val.value_selection_id.id if val.value_selection_id else ''`
   - Pre-poblar en `values` todas las preguntas no compuestas de la fase que aún no tengan registro en BD, garantizando respuesta uniforme.

---

## 3. Escenarios de Aceptación (BDD Given-When-Then)

### Escenario 1: Captura reactiva de textos y selecciones
- **Given** un usuario visualizando el formulario de la Fase I del proyecto.
- **When** escribe en "Objetivo General del Proyecto" y selecciona una opción en "Sector".
- **Then** el objeto `state.values` se actualiza inmediatamente con los valores ingresados y el estado del formulario se marca como modificado (`isDirty = true`).

### Escenario 2: Persistencia completa al hacer clic en "Guardar Datos"
- **Given** un formulario con campos simples y filas en tablas compuestas modificadas.
- **When** el usuario pulsa el botón "Guardar Datos".
- **Then** el controlador `/project/form/submit` recibe tanto `data` con todos los IDs de campos simples como `composite_data` con las filas de tablas.
- **And** se actualizan o crean los registros correspondientes en `slide.project.form.value` sin sobrescribir valores válidos con vacíos.

### Escenario 3: Envío a revisión y visualización en modal de entregables
- **Given** un formulario con información cargada en campos simples y tablas.
- **When** el usuario pulsa "Enviar a Revisión".
- **Then** se guardan los datos, se genera el entregable y al abrir el modal "Abrir: Entregables" en el backend de Odoo, cada pregunta muestra su respuesta exacta en lugar de `(Sin Respuesta)` o `0`.
