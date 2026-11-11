# Plan de Implementación SDD: Sincronización Automática de Tasas BCV y Reparación Integral de Totales en Tablas de Proyectos (Desglose de Gastos y Tablas Compuestas)

## 1. Propósito, Contexto y Valor de Negocio
- **Objetivo 1 (Tasas BCV):** Habilitar la sincronización automática y manual de la tasa oficial del dólar (BCV) en el modelo `cenipa.exchange.rate`, incorporando consumo de API externa resiliente (DolarAPI oficial con fallback a BCV), botón interactivo en la vista formulario/lista y acción programada (`ir.cron`) periódica.
- **Objetivo 2 (Totales en Tablas del Proyecto):** Reparar integralmente la renderización, cálculo en tiempo real y persistencia de las columnas y footers que dicen "Total" (específicamente en la tabla "Desglose de Gastos por Actividad" y tablas de distribución presupuestaria), asegurando que tanto la columna "Total" de cada fila (Cantidad x Costo Unitario) como el pie de tabla ("TOTAL") y el campo resumen de sumatoria vertical ("Cantidad total del Proyecto (Monto)") reflejen inmediatamente los valores calculados.
- **Objetivo 3 (Recomputo Masivo Histórico):** Normalizar a nivel de base de datos (`slide_project_form_composite_column`) los tipos de columnas desalineados (e.g. Total configurado como `char` o `float` en lugar de `computed_multiply` o `computed_sum_horizontal`), y recalcular todos los proyectos existentes mediante script CLI y acción de servidor.

---

## 2. Especificación Técnica de Modelos y Contratos (SDD)

### 2.1. Backend Odoo: `slide.project.form.composite.column` y `slide.project`
- **Normalización Automática en `SlideProjectFormCompositeColumn._auto_init`:**
  - Columnas llamadas `%Total%` en tablas de campo `%Desglose%Gasto%` se actualizan a `column_type = 'computed_multiply'`.
  - Columnas llamadas `%Cantidad%`, `%Costo%` o `%Precio%` en `%Desglose%Gasto%` se aseguran como `column_type = 'float'` si estaban como `char`.
  - Columnas llamadas `%Total%` en tablas de campo `%Distribuci%Presupuesto%` se actualizan a `column_type = 'computed_sum_horizontal'`.
- **Acción Masiva `action_recompute_all_totals` en `slide.project`:**
  - 1. Ejecuta la normalización SQL de tipos de columnas.
  - 2. Para columnas `computed_multiply` (o con nombre 'Total' en tablas de desglose de gastos):
       - Identifica de forma inteligente las columnas de Cantidad (`cantida`, `cant`) y Costo Unitario (`costo`, `precio`, `unitario`).
       - Extrae valores numéricos parseando `value_float`, `value_integer` o `value_char` (soporte coma y punto).
       - Calcula el producto `Cantidad * Costo Unitario` y escribe tanto en `value_char` (`"{:.2f}"`) como en `value_float`.
  - 3. Para columnas `computed_sum_horizontal`:
       - Suma todas las columnas numéricas excluyendo la columna de total o autosecuencia.
       - Escribe en `value_char` y `value_float`.
  - 4. Para campos `computed_sum_table` (como "Cantidad total del Proyecto (Monto)"):
       - Acumula los valores de las filas para la columna objetivo. Si la celda objetivo es de tipo `computed_multiply` o `computed_sum_horizontal`, utiliza el valor calculado.
       - Actualiza `value_float` y `value_char` en `slide.project.form.value`.
  - 5. Para proyectos `slide.project`:
       - Recomputa `exchange_rate`, `total_amount_current_year` y `total_amount_ves`.

### 2.2. Frontend OWL: `dynamic_project_form.js`
- **Detección Dinámica Universal de Columnas Calculadas (`isComputedMultiplyColumn` e `isComputedSumHorizontalColumn`):**
  - Identificar si una columna es de multiplicación por `col.type === 'computed_multiply'` o si su nombre contiene `total` Y la tabla dispone de columnas de cantidad (`cantida`, `cant`, `unidades`, `meta`) y costo/precio (`costo`, `precio`, `unitario`, `valor`, `monto`), o si el nombre del campo incluye `desglose` o `gasto`.
  - Identificar si una columna es de suma horizontal si `col.type === 'computed_sum_horizontal'` o si su nombre contiene `total` en tablas de distribución/cronograma/financiera/presupuesto.
- **Cálculo Robusto en `getHorizontalMultiply(row, field)`:**
  - Buscar columnas `qtyCol` y `costCol`.
  - Extraer valores admitiendo coma o punto decimal (`1,5` -> `1.5`).
  - Si ambos tienen valor, retornar `(qty * cost).toFixed(2)`.
  - Fallback: si no hay cantidad/costo pero hay un valor previo guardado en la celda de total (`row.cells[totalCol.id]`), preservarlo.
- **Cálculo Resiliente en `getTableVerticalSum(field)`:**
  - Si `field.target_column_id` está definido, calcular la suma vertical sobre dicha columna.
  - Fallback automático: si `target_column_id` es falso o nulo (configuración incompleta en Form Builder), buscar en la fase actual alguna tabla `composite` con columna llamada "total", "monto" o de tipo `computed_multiply` para proveer la sumatoria de inmediato.
- **Cálculo en `getColumnVerticalTotal(fieldId, col)`:**
  - Evaluar la sumatoria vertical invocando `getHorizontalMultiply` o `getHorizontalSum` cuando la columna corresponda a estas fórmulas, sumando fila por fila y retornando con 2 decimales (`toFixed(2)`).
- **Template QWeb (`DynamicProjectForm.xml`):**
  - Evaluar `isComputedMultiplyColumn(col, field)` e `isComputedSumHorizontalColumn(col, field)` antes de los inputs genéricos para asegurar que la columna Total siempre sea de solo lectura calculada con estilo `text-success font-weight-bold text-right`.
  - En el pie de tabla (`tfoot`), verificar si la columna es numérica o calculada mediante `isNumericCol(col, field)`. Mostrar la etiqueta "TOTAL:" en la primera columna no numérica y el badge verde con `getColumnVerticalTotal(field.id, col)` en las columnas numéricas y calculadas.
- **Interacción en Vivo (`onCompositeCellInput`):**
  - Al cambiar cualquier celda de la fila, recalcular inmediatamente las columnas de multiplicación y suma horizontal para que tanto la celda "Total" como el footer "TOTAL" y los campos `computed_sum_table` cambien en tiempo real al escribir.
- **Invalidación de Caché de Assets:**
  - Incrementar el identificador de versión / cache buster (`CACHE_BUST_ID`) para forzar a Odoo a recompilar el bundle frontend.

---

## 3. Escenarios de Aceptación Given-When-Then

- **Escenario 1 (Cálculo en Vivo de "Desglose de Gastos por Actividad"):**
  - DADO QUE un usuario abre la tabla "Desglose de Gastos por Actividad" y agrega una fila
  - CUANDO escribe "5" en la columna "Cantidad" y "20.50" en la columna "Costo Unitario"
  - ENTONCES la columna "Total" de esa fila refleja automáticamente "102.50"
  - Y el pie de tabla de la columna "Total" refleja la sumatoria acumulada "102.50"
  - Y el campo "Cantidad total del Proyecto (Monto)" refleja el mismo total sincronizado.

- **Escenario 2 (Persistencia y Carga de Datos Guardados):**
  - DADO QUE se guardan las filas de la tabla
  - CUANDO se recarga la página o se vuelve a consultar el proyecto
  - ENTONCES la columna "Total" y el pie de tabla continúan mostrando "102.50" sin quedar en blanco.

- **Escenario 3 (Recomputo de Datos Históricos Existentes):**
  - DADO QUE existen proyectos con celdas de desglose de gastos cargadas en el pasado
  - CUANDO se ejecuta la acción de recomputo masivo (`action_recompute_all_totals` o `recompute_project_totals.py`)
  - ENTONCES todas las celdas de la columna Total se calculan y guardan en la base de datos, los campos `computed_sum_table` se actualizan y los montos en Bs. se recalculan con la tasa vigente.

---

## 5. Especificación y Configuración Explícita de Multiplicación (Col1 x Col2)

### 5.1. Backend Odoo: `slide.project.form.composite.column`
- **Nuevos Campos Relacionales:**
  - `multiply_col1_id`: `Many2one('slide.project.form.composite.column', string='Primera Columna (Col1)')`
  - `multiply_col2_id`: `Many2one('slide.project.form.composite.column', string='Segunda Columna (Col2)')`
  - Restricción de dominio: Ambas deben pertenecer a la misma tabla (`field_id`).
- **Vista Formulario (`slide_project_form_views.xml`):**
  - Campos visibles y obligatorios cuando `column_type == 'computed_multiply'`.
- **Auto-inicialización SQL (`_auto_init`):**
  - Si existen columnas `computed_multiply` sin `multiply_col1_id` ni `multiply_col2_id`, vincular automáticamente a la columna de Cantidad y a la columna de Costo Unitario de la misma tabla.
- **API Controller (`project_form_controller.py`):**
  - Enviar `multiply_col1_id` y `multiply_col2_id` en el schema serializado hacia el frontend.

### 5.2. Frontend OWL: `dynamic_project_form.js`
- **Cálculo Directo por ID de Columna:**
  - `getHorizontalMultiply(row, field, col)`: Si `col.multiply_col1_id` y `col.multiply_col2_id` están presentes, multiplicar los valores de esas dos columnas directamente.
  - Fallback por heurística si no estuviesen configuradas.
- **Re-renderizado Reactivo Inmediato en OWL (`onCompositeCellInput`):**
  - Reasignar inmutablemente el array `this.state.compositeValues[fieldId] = [...this.state.compositeValues[fieldId]]` y el objeto `this.state.compositeValues = Object.assign({}, this.state.compositeValues)` para disparar el proxy reactivo de OWL 1 y refrescar los totales por fila, footers y campos dependientes al teclear.

---

## 7. Fase 7: Extracción de Funciones Puras Independientes de `this` en OWL (Resolución de TypeError y Renderizado de Totales)

### 7.1. Causa Raíz Demostrada
- En OWL 1 (Odoo 15), la directiva de compilación de plantillas QWeb (`formatExpression` en `owl.js`) evalúa los métodos invocados como bare calls (`getHorizontalMultiply(row, field, col)`) dentro del scope de renderizado QWeb (`scope`), por lo que el `this` en tiempo de ejecución **NO** es la instancia del componente `DynamicProjectForm`.
- Cualquier llamada interna a `this.parseNumber(...)`, `this.isComputedMultiplyColumn(...)` o `this.isNumericCol(...)` lanza inmediatamente `TypeError: Cannot read property 'parseNumber' of undefined` o `this.parseNumber is not a function`.
- Como OWL atrapa silenciosamente los fallos de renderizado en los nodos con error, las celdas de total de cada fila, los badges del pie de tabla y el campo resumen de sumatoria vertical quedan completamente vacíos o no se renderizan.

### 7.2. Especificación Técnica de Funciones Puras (Module-Level Functions)
- **`parseNumber(val)` (Pura):** Convierte cadenas numéricas con coma o punto decimal (`1,5` o `550.00`) a `float` válido sin invocar ningún miembro de instancia. Retorna `0` si es inválido.
- **`getCellValue(row, colId)` (Pura):** Obtiene de forma resiliente el valor de una celda desde `row.cells[colId]` o `row.cells[String(colId)]`.
- **`isComputedMultiplyColumn(col, field)` (Pura):** Determina si una columna es de multiplicación por tipo o nombre (`computed_multiply` o "total" en tablas de gastos).
- **`isComputedSumHorizontalColumn(col, field)` (Pura):** Determina si una columna es de suma horizontal por tipo o heurística.
- **`isNumericCol(col, field)` (Pura):** Determina si una columna es numérica para mostrar totales en el pie de tabla.
- **`calculateRowMultiply(row, field, col)` (Pura):**
  1. Si `col` tiene `multiply_col1_id` y `multiply_col2_id`, extrae y multiplica sus celdas mediante `parseNumber`.
  2. Si no, busca columnas heurísticas de cantidad y costo unitario.
  3. Si la fila ya cuenta con un total guardado numérico > 0 (`row.cells[col.id]`), lo retorna como fallback.
  4. Si no, multiplica las columnas numéricas que no sean de total ni autosecuencia.
  5. Retorna siempre una cadena con dos decimales (`"0.00"`).
- **`calculateRowSum(row, field)` (Pura):** Suma todas las columnas numéricas de la fila.
- **`calculateTableVerticalSum(field, schema, compositeValues, values)` (Pura):** Acumula la sumatoria vertical para campos `computed_sum_table`, iterando las filas de la tabla objetivo con fallback inteligente y fallback al valor precargado en `values[field.id]`.
- **`calculateColumnVerticalTotal(fieldId, col, schema, compositeValues)` (Pura):** Calcula el total vertical de cada columna de la tabla para el footer.

### 7.3. Integración en `DynamicProjectForm`
- En `setup()`: Asignar todas las funciones puras como propiedades de `this` y aplicar `.bind(this)` a los métodos utilizados en la plantilla.
- En los métodos de la clase: Llamar directamente a las funciones de módulo puras sin depender de `this`.
- En el template QWeb:
  - Celdas de fila: `<t t-esc="getHorizontalMultiply(row, field, col) || getCellValue(row, col.id) || '0.00'"/>`
  - Pie de tabla: `<t t-esc="getColumnVerticalTotal(field.id, col)"/>`
  - Resumen vertical: `t-att-value="getTableVerticalSum(field) || (state.values[field.id] ? parseFloat(state.values[field.id]).toFixed(2) : '0.00')"`
  - Contravalor en Bs: `<t t-esc="formatVesTableSum(field)"/>`
- **Invalidación de Bundles:** Incrementar `CACHE_BUST_ID = '1781900'` y `CENIPA_DYNAMIC_FORM_VERSION = '20261111_030000'`. Purgar bundles de frontend sin tocar adjuntos de usuario (709, 738).

---

## 8. Fase 8: Migración a Lectura Pura Reactiva de Estado en OWL 1 (Estándar Odoo 15)

### 8.1. Principio Arquitectónico en Odoo 15 OWL 1
- En OWL 1 (Odoo 15), las plantillas QWeb (`t-esc`, `t-att-value`, `t-if`) están concebidas para la lectura directa e inmutable de propiedades del estado reactivo (`state.values[field.id]`, `state.columnTotals[field.id][col.id]`, `row.cells[col.id]`), **NO** para la evaluación de llamadas a funciones o métodos de instancia con argumentos complejos durante el ciclo de vida del virtual DOM.
- Cualquier invocación a funciones evaluadas en `<t t-esc="fn(...)"/>` corre el riesgo de fallar en tiempo de renderizado por el compilador de expresiones de QWeb, provocando la pérdida silenciosa de nodos en el DOM.

### 8.2. Especificación Técnica
- **Estado Reactivo (`this.state`):**
  - Incorporación de `columnTotals: {}` para almacenar de forma centralizada los totales verticales de cada columna por tabla.
  - Campos `computed_sum_table` sincronizados directamente en `state.values[field.id]`.
- **Motor Centralizado de Recomputo (`recomputeAllFormTotals`):**
  - Recorre tablas compuestas y sus filas, calculando los productos de multiplicación (`Cantidad * Costo Unitario`) y sumas horizontales en `row.cells[col.id]`.
  - Acumula los totales verticales de cada columna numérica para el footer en `state.columnTotals[field.id][col.id]`.
  - Calcula la sumatoria vertical para los campos `computed_sum_table` en `state.values[field.id]`.
  - Se ejecuta en `loadSchema()`, `onCompositeCellInput()`, `addRow()` y `removeRow()`.
- **Plantilla QWeb Declarativa:**
  - Celdas de fila: `<t t-esc="(row.cells and (row.cells[col.id] || row.cells[String(col.id)])) || '0.00'"/>`
  - Footer de tabla: `<t t-esc="(state.columnTotals[field.id] and (state.columnTotals[field.id][col.id] || state.columnTotals[field.id][String(col.id)])) || '0.00'"/>`
  - Campo `computed_sum_table`: `t-att-value="state.values[field.id] ? parseFloat(state.values[field.id]).toFixed(2) : '0.00'"`
  - Contravalor estimado en Bs: `Bs. <t t-esc="(parseFloat(state.values[field.id]) * (state.currentRate || 1.0)).toLocaleString('es-VE', { minimumFractionDigits: 2, maximumFractionDigits: 2 })"/>`

---

## 9. Plan de Ejecución Inmediato (Fase 8)
1. [x] Demostrar matemáticamente en Node con datos de producción que `recomputeAllFormTotals` genera exactamente `6504.00` para el campo 55 y columna 114.
2. [x] Refactorizar `dynamic_project_form.js` para desacoplar el template de métodos de instancia y vincularlo al estado reactivo puro.
3. [x] Verificar compatibilidad estricta de sintaxis JS con Node de producción.
4. [x] Subir cambios a Git (`origin/main`).
5. [x] Desplegar en servidor de producción `172.17.88.32` (`/home/cfuentes/seminar`).
6. [x] Purgar bundles compilados de frontend preservando adjuntos 709 y 738.
7. [x] Reiniciar `seminar-web-1` y verificar respuesta HTTP 200 con el bundle `20261111_063000`.
8. [x] Asentar en `context/log.md` mediante `append_log.py`.

---

## 10. Fase 9: Eliminación Radical de Expresiones JS y Constructores Globales en Plantillas OWL 1 (Cero Invocaciones a String, parseFloat o toLocaleString)

### 10.1. Diagnóstico Definitivo del Error en Odoo 15 OWL 1
- **Compilador QWeb de OWL 1 (`owl.js`):** El analizador léxico de expresiones de OWL 1 posee una lista cerrada de palabras reservadas (`RESERVED_WORDS`):
  `true, false, NaN, null, undefined, debugger, console, window, in, instanceof, new, function, return, this, eval, void, Math, RegExp, Array, Object, Date`.
- **Ausencia de `String` y `parseFloat`:** Los constructores y funciones globales estándar de JavaScript `String(...)` y `parseFloat(...)` **NO** forman parte de `RESERVED_WORDS`.
- **Transformación de Contexto:** Cuando una plantilla QWeb contiene `String(col.id)` o `parseFloat(state.values[field.id])`, el compilador de OWL 1 las transforma en `context["String"](context["col"].id)` y `context["parseFloat"](...)`.
- **Fallo Catastrófico en Runtime:** Al no estar definidas en el componente `DynamicProjectForm`, la ejecución arroja silenciosamente `TypeError: context.String is not a function` o `context.parseFloat is not a function`, abortando la renderización de las filas de la tabla y del bloque de contravalor del proyecto, provocando que tanto la celda Total como el input de monto queden en blanco.

### 10.2. Especificación Técnica de Limpieza Radical (100% Declarativa)
1. **Atributos Booleanos Estáticos en Schema:**
   - Durante `loadSchema()` y `recomputeAllFormTotals()`:
     - Cada columna `col` recibe:
       - `col.is_computed = true/false` (calculado en backend o por heurística).
       - `col.is_numeric = true/false`.
     - Cada campo compuesto `field` recibe:
       - `field.has_numeric_columns = true/false`.
   - En el template QWeb:
     - `<t t-if="col.is_computed">`: Cero llamadas a funciones.
     - `<t t-if="col.is_numeric">`: Cero llamadas a funciones.
     - `<t t-if="field.has_numeric_columns and state.compositeValues[field.id] and state.compositeValues[field.id].length > 0">`: Cero llamadas a funciones.

2. **Propiedades Preformateadas en el Estado Reactivo (`this.state`):**
   - `state.sumTableFormatted[field.id]`: Cadena ya formateada a 2 decimales (ej. `"6504.00"`).
   - `state.sumTableVes[field.id]`: Cadena ya formateada en Bolívares con formato venezolano (ej. `"5.848.851,33"`).
   - `state.sumTableHasValue[field.id]`: Booleano puro indicando si el total > 0.
   - `state.formattedBcvRate`: Cadena con la tasa BCV (ej. `"899.27"`).
   - `state.columnTotals[field.id][col.id]`: Cadena ya formateada a 2 decimales para el footer.
   - `row.cells[col.id]`: Cadena formateada para la celda de multiplicación de cada fila.

3. **Cero Constructores Globales ni Expresiones Complejas en Template:**
   - Celda Total: `<t t-esc="row.cells[col.id] || '0.00'"/>`
   - Footer Total: `<t t-esc="state.columnTotals[field.id][col.id] || '0.00'"/>`
   - Input Monto Total: `t-att-value="state.sumTableFormatted[field.id] || '0.00'"`
   - Contravalor Bs: `Bs. <t t-esc="state.sumTableVes[field.id] || '0.00'"/>`
   - Tasa BCV: `(Tasa BCV: <t t-esc="state.formattedBcvRate"/> Bs/$)`

### 10.3. Plan de Tareas Fase 9
1. [ ] Modificar `DynamicProjectForm.setup()` para inicializar `sumTableFormatted`, `sumTableVes`, `sumTableHasValue`, `formattedBcvRate`.
2. [ ] Modificar `loadSchema()` y `recomputeAllFormTotals()` para inyectar `col.is_computed`, `col.is_numeric`, `field.has_numeric_columns` y poblar todas las cadenas formateadas.
3. [ ] Limpiar `DynamicProjectForm.template` eliminando completamente `isComputedMultiplyColumn`, `isComputedSumHorizontalColumn`, `isNumericCol`, `hasNumericColumn`, `getCellValue`, `String(...)`, `parseFloat(...)`, `.toFixed(...)` y `.toLocaleString(...)`.
4. [ ] Probar compilación y ejecución matemática en Node.
5. [ ] Subir a Git, desplegar en producción `172.17.88.32`, purgar assets y reiniciar `seminar-web-1`.
6. [ ] Validar en producción y asentar en `context/log.md`.


