# Plan de Implementación (SDD) - Módulo de Actas Oficiales de Calificaciones eLearning (UBV / CENIPA)

## 1. Propósito, Contexto y Valor de Negocio

### 1.1. Objetivo y Causa Raíz
En el marco de los diplomados y programas de formación técnica no conducente a grado avalados conjuntamente por la **Universidad Bolivariana de Venezuela (UBV)** y el **Centro Nacional de Investigación de Pesca y Acuicultura (CENIPA)**, los instructores y coordinadores académicos requieren emitir actas oficiales de calificaciones finales por cada unidad curricular / clase impartida.

Hasta ahora, la emisión de actas dependía de transcripciones manuales en hojas de cálculo externas a partir de los registros de `website_slides` y `custom_quiz_elearning`, lo que introducía riesgos de discrepancia, errores tipográficos en notas y números de cédula, y lentitud administrativa.

El nuevo módulo **`addons/elearning_grade_acta`** sistematiza este flujo directamente en Odoo 15:
1. Permite crear actas formales asociadas al Curso (`slide.channel`) y a la Clase / Unidad Curricular (`slide.slide`).
2. Automatiza la carga de todos los estudiantes inscritos (`slide.channel.partner`) extrayendo sus calificaciones obtenidas en quizzes y evaluaciones (`slide.quiz.grade`).
3. Traduce de manera determinista las notas numéricas (0-20) a palabras en español oficial (*"DIECIOCHO"*, *"VEINTE"*, etc.).
4. Calcula automáticamente estadísticas reglamentarias (total de matriculados, aprobados, reprobados, inasistencias y retirados).
5. Exporta un archivo Excel (`.xls`) con estricto apego al formato tipográfico, encabezados, firmas y márgenes oficiales exigidos por la Dirección General de Producción y Recreación de Saberes de la UBV.

---

## 2. Especificación Técnica de la Arquitectura (Spec-Driven Development)

### 2.1. Modelo Principal: `slide.grade.acta`
- **Ubicación:** `addons/elearning_grade_acta/models/grade_acta.py`
- **Herencia:** `mail.thread`, `mail.activity.mixin` (si están disponibles en el entorno)
- **Campos Principales:**
  - `name` (`Char`, readonly, default='Nuevo'): Secuencia automática `ACTA/%(year)s/%(range_month)s/%(range_day)s/...`
  - `state` (`Selection`: `draft`, `confirmed`, `done`, `cancel`): Ciclo de vida del acta con bloqueo de edición al emitir (`done`).
  - `channel_id` (`Many2one`: `slide.channel`, required): Curso o diplomado de origen.
  - `slide_id` (`Many2one`: `slide.slide`, required, domain="[('channel_id', '=', channel_id)]"): Clase o unidad curricular evaluada.
  - `date` (`Date`, required, default=today): Fecha de emisión.
  - `institution`, `general_direction`, `national_coordination`, `regional_coordination` (`Char`): Identificación institucional UBV / CENIPA.
  - `academic_period`, `term`, `program_name`, `curricular_unit`, `section` (`Char`): Metadatos académicos.
  - `teacher_id` (`Many2one`: `res.partner`): Docente o instructor responsable.
  - `line_ids` (`One2many`: `slide.grade.acta.line`): Detalle por participante.
  - `total_students`, `total_passed`, `total_failed`, `total_absent`, `total_withdrawn` (`Integer`, computados): Métricas de rendimiento.

- **Métodos Clave:**
  - `action_load_students()`: Busca estudiantes inscritos en el curso; para cada uno consulta su nota en `slide.quiz.grade` o `slide.slide.partner`, extrae su nacionalidad/cédula y nombres desglosados, e inicializa las líneas del acta.
  - `_convert_grade_to_words(grade)`: Mapeo de valores decimales/enteros (0 a 20) a texto en español en mayúsculas.
  - `_extract_partner_name_ci(partner)`: Desglosa cédula (separando prefijo V/E/J) y particiona apellidos y nombres.
  - `action_export_xls()`: Construye el binario `.xls` mediante la librería `xlwt`, configurando estilos institucionales, bordes, encabezados combinados (merge cells), fórmulas y firmas legales.

### 2.2. Modelo de Detalle: `slide.grade.acta.line`
- **Ubicación:** `addons/elearning_grade_acta/models/grade_acta_line.py`
- **Campos:**
  - `acta_id` (`Many2one`: `slide.grade.acta`, ondelete='cascade', required)
  - `partner_id` (`Many2one`: `res.partner`, required)
  - `sequence` (`Integer`, default=10)
  - `nationality` (`Selection`: `V`, `E`, default='V')
  - `identification_id` (`Char`, string="Cédula de Identidad")
  - `first_name`, `second_name`, `first_lastname`, `second_lastname` (`Char`)
  - `grade_num` (`Float`, digits=(4, 2), string="Calificación Numérica (0-20)")
  - `grade_words` (`Char`, string="Calificación en Letras")
  - `condition` (`Selection`: `approved`, `failed`, `absent`, `withdrawn`)
  - `observations` (`Text`)

---

## 3. Escenarios de Aceptación (Given - When - Then)

### Escenario 1: Creación de Acta y Carga Automática de Estudiantes
- **Given:** Un curso eLearning con 15 estudiantes inscritos y con calificaciones asentadas en quizzes (`slide.quiz.grade`).
- **When:** Un usuario con permisos de gestión académica crea un registro en `slide.grade.acta`, selecciona el curso y la lección evaluada, y pulsa "Cargar Estudiantes".
- **Then:** El sistema genera 15 líneas en `slide.grade.acta.line` con la cédula, nombres desglosados, nota numérica, nota en letras y condición (`approved` si nota >= 10.0, `failed` si nota < 10.0) sin duplicidades.

### Escenario 2: Conversión Numérica a Palabras
- **Given:** Una línea de calificación con nota numérica `18.5`.
- **When:** Se ejecuta el onchange o la carga del estudiante.
- **Then:** El campo `grade_words` se actualiza automáticamente a `"DIECIOCHO"` (o redondeo normativo según escala UBV 0-20) y la condición se marca como Aprobado.

### Escenario 3: Exportación Oficial en Formato Excel (.xls)
- **Given:** Un acta confirmada con sus estudiantes y estadísticas calculadas.
- **When:** El usuario pulsa "Exportar Formato Oficial UBV (.xls)".
- **Then:** El controlador/asistente genera un archivo binario `.xls` estructurado con los logos y encabezados institucionales de la UBV, títulos de columnas exactos, datos del docente y firmas preformateadas, descargable de inmediato en el navegador.

---

## 4. Checklist de Tareas y Verificación

- [x] Resguardar el módulo `addons/elearning_grade_acta/` en el árbol de trabajo.
- [x] Restaurar los 52 archivos de configuración y controladores a su estado correcto de `HEAD`.
- [x] Validar sintaxis y compilación Python de los modelos del nuevo módulo.
- [x] Validar que todas las vistas XML sean sintácticamente válidas.
- [x] Ingerir el módulo `elearning_grade_acta` en el Wiki `/context` ejecutando los extractores AST (`extract_odoo_module.py` y `generate_hierarchical_module_tree.py`).
- [x] Auditar integridad referencial del Wiki con `lint_wiki.py`.
- [x] Asentar la bitácora atómicamente en `context/log.md` con `append_log.py`.
- [x] Comitear formalmente los cambios en la rama `develop`.
