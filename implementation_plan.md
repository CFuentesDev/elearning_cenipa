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

## 4. Plan de Ejecución Inmediato
1. [x] Implementar sincronización de tasa BCV en `cenipa_exchange_rate.py`, vistas y cron.
2. [ ] Mejorar `addons/custom_quiz_elearning/models/slide_project_form.py` con auto-init SQL para normalizar tipos de columna en la base de datos.
3. [ ] Mejorar `action_recompute_all_totals` en `addons/custom_quiz_elearning/models/slide_project.py` con resolución inteligente de Cantidad x Costo y persistencia dual (`value_char` y `value_float`).
4. [ ] Refactorizar `addons/custom_quiz_elearning/static/src/js/dynamic_project_form.js`:
   - Añadir helpers `isComputedMultiplyColumn`, `isComputedSumHorizontalColumn`, `isNumericCol`.
   - Refactorizar `getHorizontalMultiply`, `getHorizontalSum`, `getColumnVerticalTotal`, `getTableVerticalSum`, `onCompositeCellInput`.
   - Ajustar el template QWeb para usar los helpers y renderizar los badges de pie de tabla y celdas de forma reactiva e infalible.
5. [ ] Verificar sintaxis Python (`py_compile`) y JavaScript (`node -c`).
6. [ ] Actualizar documentación y registrar en `context/log.md` mediante `append_log.py`.
7. [ ] Sincronizar y comitear a ramas `main` y `develop`.
