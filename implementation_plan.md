# Plan de Implementación SDD: Sincronización Automática de Tasas BCV y Reparación de Totales en Tablas de Proyectos

## 1. Propósito, Contexto y Valor de Negocio
- **Objetivo 1 (Tasas BCV):** Habilitar la sincronización automática y manual de la tasa oficial del dólar (BCV) en el modelo `cenipa.exchange.rate`, incorporando consumo de API externa resiliente (DolarAPI oficial con fallback a BCV), botón interactivo en la vista formulario/lista y acción programada (`ir.cron`) diaria.
- **Objetivo 2 (Totales en Tablas del Proyecto):** Reparar la renderización, cálculo en tiempo real y persistencia de las columnas y footers que dicen "Total" (`computed_sum_horizontal`, `computed_multiply`, `computed_sum_table` y columnas numéricas de pie de tabla) en el motor de proyectos de `custom_quiz_elearning` (frontend OWL, controlador backend y persistencia ORM).

## 2. Especificación Técnica de Modelos y Contratos (SDD)

### 2.1. Backend Odoo 18 / 15: `cenipa.exchange.rate`
- **Modelo:** `cenipa.exchange.rate`
- **Nuevos Métodos:**
  - `@api.model def action_fetch_bcv_rate(self)`:
    - Consulta `https://ve.dolarapi.com/v1/dolares/oficial` (timeout 10s, sin verificación SSL restrictiva para compatibilidad con entornos gubernamentales).
    - Extrae `promedio` (tasa en Bs./USD) y `fechaActualizacion`.
    - Si existe un registro con `date = context_today()`, actualiza `rate`, `name`, `source = 'bcv_api'`.
    - Si no existe, crea un nuevo registro con `name = 'Tasa Oficial BCV - ' + fecha`, `date = today`, `rate = valor`, `source = 'bcv_api'`, `active = True`.
    - Llama a `_sync_projects_exchange_rate()` para actualizar proyectos vinculados.
    - Retorna `ir.actions.client` de tipo `display_notification` con título y mensaje informativo del valor obtenido.
- **Vistas XML (`cenipa_exchange_rate_views.xml`):**
  - Añadir `<header>` en `view_cenipa_exchange_rate_form` con botón `<button name="action_fetch_bcv_rate" type="object" string="Sincronizar con API BCV" class="btn-primary" icon="fa-refresh"/>`.
  - Añadir botón de acción en la vista tree para sincronización rápida.
- **Datos y Cron (`cenipa_exchange_rate_data.xml`):**
  - Registro `ir.cron` con id `ir_cron_sync_cenipa_exchange_rate`:
    - `interval_number = 6`, `interval_type = 'hours'`
    - `model_id = ref('model_cenipa_exchange_rate')`
    - `state = 'code'`, `code = 'model.action_fetch_bcv_rate()'`

### 2.2. Controlador Backend: `project_form_controller.py`
- **Corrección en `get_form_schema` (Línea 430):**
  - Incluir `'computed_sum_horizontal'` y `'computed_multiply'` en la condición de extracción de celdas:
    ```python
    if cell.column_id.column_type in ['char', 'auto_sequence', 'correlative_selection', 'related', 'computed_sum_horizontal', 'computed_multiply']:
        row_data['cells'][str(cell.column_id.id)] = cell.value_char or ''
    ```
  - Blindar la lectura de celdas para que las claves se indexen tanto como string `str(cell.column_id.id)` como numérico en `cells`.
- **Corrección en guardado de celdas:**
  - Garantizar que las sumas y multiplicaciones calculadas se guarden siempre en `value_char` de la celda correspondiente y se actualicen los valores de las filas.

### 2.3. Frontend OWL: `dynamic_project_form.js`
- **Ergonomía de Inputs en Celdas de Tabla:**
  - Cambiar inputs numéricos a `<input type="number" step="any" .../>` para admitir decimales en cualquier configuración de teclado y navegador.
  - Implementar método `onCompositeCellInput(ev, fieldId, row, col)`:
    - Asigna `row.cells[col.id] = ev.target.value` y `row.cells[String(col.id)] = ev.target.value`.
    - Recalcula inmediatamente las columnas calculadas de la misma fila (`computed_sum_horizontal` y `computed_multiply`).
    - Invoca `markDirty()`.
- **Robustez en `getHorizontalSum`, `getHorizontalMultiply` y `getColumnVerticalTotal`:**
  - Acceder a `row.cells[col.id] || row.cells[String(col.id)]`.
  - Parsear correctamente números con comas o puntos.
  - En `getColumnVerticalTotal`: sumar correctamente tanto columnas `'float'`, `'integer'`, `'computed_sum_horizontal'` como `'computed_multiply'`.
  - Asegurar que el footer de totales se renderice visiblemente con formato decimal adecuado (`toFixed(2)`).

## 3. Escenarios de Aceptación Given-When-Then
- **Escenario 1 (Sincronización BCV):**
  - DADO QUE el administrador hace clic en "Sincronizar con API BCV" en el formulario de tasas
  - CUANDO el sistema consulta el endpoint oficial
  - ENTONCES el registro se actualiza con la tasa vigente (aprox. 899.2705 Bs/$), se notifica en pantalla y se sincroniza a los proyectos sin tasa válida.
- **Escenario 2 (Totales en Tablas Dinámicas):**
  - DADO QUE un estudiante o tutor ingresa datos en una tabla con columnas de Total o visualiza el pie de tabla
  - CUANDO escribe números en las columnas numéricas (ej. Enero..Diciembre o Cantidad x Costo)
  - ENTONCES la columna "Total" se actualiza al instante con el valor correcto y el pie de tabla ("TOTAL") refleja la sumatoria vertical acumulada sin quedar en blanco.
- **Escenario 3 (Persistencia de Totales):**
  - DADO QUE se guardan los datos del proyecto
  - CUANDO se recarga la página o se descarga el reporte
  - ENTONCES los valores calculados de las columnas "Total" se mantienen intactos y no desaparecen.

## 4. Plan de Ejecución Inmediato
1. [ ] Modificar `cenipa_exchange_rate.py` para añadir `action_fetch_bcv_rate()`.
2. [ ] Modificar `cenipa_exchange_rate_views.xml` para añadir el botón de sincronización en form y tree.
3. [ ] Modificar `cenipa_exchange_rate_data.xml` para configurar el cron automático.
4. [ ] Modificar `project_form_controller.py` para cargar celdas `computed_sum_horizontal` y `computed_multiply`.
5. [ ] Modificar `dynamic_project_form.js` para añadir `step="any"`, `onCompositeCellInput`, robustez de indexación y renderizado en footers/columnas de Total.
6. [ ] Validar sintaxis Python y JavaScript.
7. [ ] Actualizar documentación en `/context` y ejecutar `append_log.py`.
