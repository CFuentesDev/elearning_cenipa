# Context Log

Historial de cambios y actualizaciones en el Wiki / Context de CENIPA.

## [2026-10-12] Corrección y Sincronización Automática de Tasa de Cambio BCV en Proyectos
* **Diagnóstico de Causa Raíz:**
  - Los 87 proyectos existentes en la base de datos conservaban `exchange_rate = 1.0000` (inicializado por defecto en columnas SQL de Postgres), lo que congelaba la tasa y el contravalor VES.
  - La condición previa `if not rec.exchange_rate or rec.exchange_rate <= 0` evaluaba a `False` para `1.0000`, impidiendo la actualización con la tasa oficial activa (`875.6505 Bs/$`).
  - En los controladores (`project_form_controller.py`) y frontend OWL (`dynamic_project_form.js`), las expresiones `project.exchange_rate or current_bcv_rate` evaluaban a `1.0` debido a su naturaleza truthy en Python/JS.
* **Modelo `slide.project` y `cenipa.exchange.rate`:**
  - Añadido valor por defecto `default=_default_exchange_rate` apuntando dinámicamente a la última tasa oficial de `cenipa.exchange.rate`.
  - En `_compute_exchange_rate`, `create` y `write`: sanitización automática que detecta tasas dummy (`<= 1.0`) o anómalas (`> 100000.0`) y asigna la tasa BCV oficial para la fecha del proyecto o actual.
  - En `cenipa.exchange.rate`: ganchos en `create` y `write` (`_sync_projects_exchange_rate`) para propagar automáticamente la nueva tasa oficial a proyectos que aún conserven tasa dummy o nula.
  - En `_auto_init`: script de migración SQL que actualizó de forma inmediata el 100% de los proyectos en la base de datos (87/87) a la tasa oficial de 875.6505 Bs/$ y recalculó `total_amount_ves`.
  - Añadido método de acción backend `action_update_exchange_rate` con botón interactivo en la vista formulario (`gestion_proyectos_views.xml`) junto a `exchange_rate` para permitir refrescar la tasa en cualquier momento.
  - En la vista lista (tree view), se incorporó la columna opcional `Tasa (Bs/$)` con 4 decimales.
* **Controladores y Frontend OWL:**
  - En `project_form_controller.py`: `get_form_schema`, `get_native_data`, `submit_form` y `submit_native_data` sanitizan la tasa de cambio con fallback a `cenipa.exchange.rate.get_rate_for_date()`.
  - En `dynamic_project_form.js`: implementado el helper `getEffectiveRate()` para evitar que tasas `1.0` bloqueen el cálculo del contravalor estimado en Bolívares.
* **Reporte QWeb-PDF (`slide_project_report.xml`):**
  - Formato oficial adaptado al documento institucional *proyecto algas.docx* con cintillo ministerial MPPESCA/CENIPA embebido en base64, portada formal, ficha técnica con tablas de coordinación, Plan de la Patria (7T), matriz FODA semaforizada, desglose de actividades por fases y resumen presupuestario con desglose USD, Tasa Oficial BCV (4 decimales) y total VES.

## [2026-10-12] Explorador de Expedientes Estudiantiles y Descarga Jerárquica en ZIP por Estado, Estudiante y Curso
* **Modelo y Relaciones:**
  - En `cenipa.student.document` se integraron los campos `partner_state_id` (relacionado y almacenado), `partner_vat` (cédula con fallback a vat) y `channel_ids` (cursos del participante computados vía `slide.channel.partner` con función de búsqueda dedicada).
  - En `slide.channel` se implementó el cómputo `student_document_count`, la acción `action_view_student_dossiers` y la acción `action_download_channel_dossiers`.
  - En `slide.channel.partner` y `res.partner` se añadieron las acciones de descarga individual y múltiple de expedientes digitales (`action_download_partner_dossier`, `action_download_selected_partners_dossiers`, `action_download_student_dossier`).
* **Controlador y Generador ZIP (`student_dossier_controller.py`):**
  - Implementado el endpoint `/web/student_documents/download_dossier` con control de acceso por roles (administradores y revisores de eLearning vs participantes de portal).
  - Empaquetado en memoria (streaming con `zipfile` y `io.BytesIO`) preservando la jerarquía solicitada:
    - Expediente individual: `Expediente_[Cedula]_[Nombre]/[Tipo_Documento].[ext]`
    - Expediente por curso: `Expedientes_[Curso]/[Estado]/[Cedula] - [Nombre]/[Tipo_Documento].[ext]`
    - Expediente libre/masivo: `Expedientes_CENIPA/[Estado]/[Cedula] - [Nombre]/[Tipo_Documento].[ext]`
  - Sanitización estricta de nombres de carpetas y ficheros contra caracteres ilegales en sistemas de archivos.
* **Vistas de Odoo Backend:**
  - En `student_document_views.xml`: Incorporado `<searchpanel>` en la vista de búsqueda con filtros jerárquicos por Cursos (`channel_ids`), Estados (`partner_state_id`), Tipo de Recaudo (`document_type_id`) y Estatus (`state`).
  - Creada la acción y menú "Explorador de Expedientes" con agrupación predeterminada `Estado / Estudiante`.
  - Registrada la acción de servidor masiva "Descargar Expedientes Seleccionados (ZIP)" en el menú Acción de la vista lista.
  - En `slide_slide_views.xml`: Añadido Smart Button de Expedientes con contador de recaudos y botón de descarga de todos los expedientes del curso.
  - En `gestion_participantes_cursos.xml`: Integrada la pestaña "📂 Expediente Digital" en la ficha del participante y acción masiva para descargar expedientes seleccionados de los inscritos.
* **Pruebas Automatizadas:**
  - Creada suite `test_student_dossier.py` verificando campos relacionales, conteo por cursos, generación de endpoints y ensamblaje de la jerarquía ZIP. Cobertura ejecutada con éxito.

## [2026-10-12] Estandarización Presupuestaria en USD ($) y Cómputo Automático de Tasa BCV
* Creado el modelo `cenipa.exchange.rate` con histórico de tasas cambiarias oficiales, cálculo por fecha más cercana y restricción de administración exclusiva para administradores (`base.group_system`).
* En `slide.project`, estandarizado el campo `total_amount_current_year` a USD ($) con cómputo automático de contravalor en Bolívares (`total_amount_ves`).
* En `dynamic_project_form.js` se encapsularon métodos auxiliares en el componente OWL resolviendo el error `TypeError: scope.parseFloat is not a function`.
* En `project_form_controller.py` se corrigió el shadowing de `fields` preservando `fields.Date.context_today()`.

## [2026-10-11] Auto-Detección y Cómputo Obligatorio para 'Fecha de la Última Data'
* Implementado `_auto_init` en `slide.project.form.field` para forzar `is_computed = True` y `compute_logic = 'last_project_update'` en todas las definiciones de campo existentes en PostgreSQL asociadas a "Fecha de la Última Data".
* En `project_form_controller.py` (`get_form_schema`), se detecta automáticamente por nombre el campo y se persiste como computado en BD para que el frontend OWL lo bloquee (`disabled`) e inyecte el distintivo "Auto (Última Carga)".
* En `_compute_value_date` se agregó fallback por coincidencia de nombre para garantizar que siempre calcule la fecha más reciente de carga de información del proyecto sin depender del estado previo de la BD.

## [2026-10-11] Corrección de Error 500 en Vistas QWeb (Remover hasattr en safe_eval)
* Solucionado el fallo HTTP 500 interceptado por Nginx (`No se pudo completar la solicitud`) al acceder a cursos o al perfil de estudiante.
* Causa raíz: En el entorno de evaluación segura de QWeb de Odoo 15 (`safe_eval`), la función built-in `hasattr()` no está disponible en `_BUILTINS` y resuelve como `None`, provocando `TypeError: 'NoneType' object is not callable`.
* En `portal_student_templates.xml` se simplificó la asignación a `missing_profile_fields if missing_profile_fields is not None else partner.get_missing_student_profile_fields()` y se blindaron todas las llamadas a `len()` con `or []`.
* En `website_slides_templates.xml` se removieron las comprobaciones redundantes e inválidas de `hasattr`, evaluando directamente `not env.user.partner_id.is_student_profile_completed`, blindando `len(sidebar_missing or [])` y corrigiendo el formateador `t-attf-href`.
* Se documentó el comando de actualización en producción con `/entrypoint.sh` y `--no-http` para evitar errores de conexión a Postgres o conflicto de puertos (`Address already in use`).

## [2026-10-11] Corrección de Regla de Negocio: 'Fecha de la Última Data' Vinculada a Carga de Información
* Corregida la especificación de `compute_logic` en `slide_project_form.py`: se desacopló de `hydro.biometric.sample` y se implementó `last_project_update`.
* El campo ahora calcula automáticamente la fecha (`value_date`) a partir del `write_date`/`create_date` más reciente entre el proyecto, sus respuestas (`form_value_ids`), tablas compuestas (`composite_row_ids`) y entregables (`deliverable_ids`).
* Se actualizó `dynamic_project_form.js` sustituyendo el distintivo visual por "Auto (Última Carga)".
* Se fuerza el recálculo inmediato en el controlador tras la invocación de `/project/form/submit`.

## [2026-10-11] Deploy a producción: Merge develop a main y sincronización
* Sincronización exitosa entre `develop` y `main` con despliegue de las últimas características y correcciones:
  - Soporte de campos calculados y cómputo automático de la 'Fecha de la Última Data' a partir del Muestreo Biológico de Especies (`hydro.biometric.sample`).
  - Onboarding rápido en `/web/signup` con 4 campos esenciales y Gatekeeper de Ficha del Estudiante (`res.partner.is_student_profile_completed`).
  - Despliegue visual dinámico de campos faltantes del perfil estudiantil en el portal y sidebar.
  - Aislamiento territorial de proyectos y entregables para tutores y coordinadores regionales (`security/security.xml`).
  - Optimización ergonómica en revisión de respuestas de proyectos (sin truncamiento de texto y protección de accesos Many2one).
  - Calibración de rate limit en Nginx (300 req/min, ráfaga 100).
  - Corrección de aserción en pruebas unitarias de validación de caracteres de control.
* Se ejecutó el push a `origin/develop` y `origin/main` en GitHub.

## [2026-10-11] Optimización de Registro Rápido y Blindaje de Redirecciones
* Eliminada la carga masiva y redundante de datos geográficos (países, estados, municipios, parroquias) en `web_auth_signup` (`web_drivers`), reduciendo sustancialmente el tiempo de carga del formulario de registro rápido (Quick Signup).
* Sanitizado el parámetro `redirect` en el controlador de perfil del estudiante (`portal_student.py`) para prevenir redirecciones abiertas (Open Redirect), asegurando que solo admita rutas relativas internas (`/`).

## [2026-10-11] Soporte de Cómputo Automático para Campo 'Fecha de la Última Data' (Muestreo Biológico)
* Se integró soporte para campos calculados (is_computed, compute_logic) en el motor de formularios dinámicos de custom_quiz_elearning.
* El campo 'Fecha de la Última Data' en Fase II ahora calcula automáticamente value_date en slide.project.form.value mediante @api.depends vinculándolo al registro más reciente de hydro.biometric.sample asociado a la comunidad, parroquia o estado del proyecto.
* Se incorporó renderizado de tipo fecha en dynamic_project_form.js y dynamic_project_form_templates.xml, bloqueando la edición manual cuando es computado y visualizando el distintivo 'Auto (Muestreo Biológico)'.
* Se actualizaron los controladores /project/form/schema, /project/form/submit y /project/form/deliver, así como las plantillas en load_template_xmlrpc.py y seed_project_structure.py.

## [2026-08-11] Diagnóstico y Corrección de Quizzes en Lecciones de Video
* Documentada consulta ORM y SQL para identificar participantes con video completado y quiz pendiente por asignación posterior.


## [2026-08-11] Optimización Consulta SQL Grafana
* Actualizada consulta SQL de Grafana para partir de slide_channel_partner con LEFT JOIN a slide_quiz_grade e incluir el 100% de estudiantes inscritos.


## [2026-08-11] Unificación de Participantes mediante CTE UNION
* Actualizada consulta SQL de Grafana mediante UNION entre slide_channel_partner y slide_slide_partner para capturar al 100% de los estudiantes del tablero Participantes por Estado.


## [2026-08-11] Corrección de Filtrado de Grafana (Caso DAVID ALCOCER)
* Agregada prevención contra variables 'All' o vacías en Grafana y vinculación con slide_enroll_request para evitar filtrados de estudiantes.


## [2026-08-11] Diagnóstico de Registro Específico (DAVID ALCOCER)
* Añadidos scripts SQL de diagnóstico atómico para auditar partner_id, channel_id y estado de DAVID ALCOCER directamente en PostgreSQL.


## [2026-08-11] Soporte Multi-curso en Grafana (Agrupamiento por partner_id)
* Sustituido agrupamiento por (partner_id, channel_id) a (partner_id) para evitar registros omitidos en estudiantes inscritos en múltiples cursos.


## [2026-08-11] Consulta basada directamente en slide_slide_partner
* Cambiado el origen de la consulta a slide_slide_partner para garantizar paridad 100% de registros con el panel de Interacciones por Estado.


## [2026-08-11] Ajuste de Promedio sobre 20 y Clasificación por Curso en Grafana
* Documentada consulta SQL con AVG(sqg.grade) para escala de 0 a 20 y filtrado explícito por sc.name para evitar filas duplicadas entre cursos.


## [2026-08-11] Unión Definitiva CTE e Integración Promedio sobre 20
* Combinada la tabla course_participants (slide_channel_partner UNION slide_slide_partner) con AVG(sqg.grade) para reflejar los 9 participantes del tablero superior.


## [2026-08-11] Consulta Multi-Curso Flexible Grafana
* Permitido el valor 'Todos' en variable $Curso para desplegar a los participantes en sus respectivos cursos correspondientes.


## [2026-08-11] Consulta Grafana sin cláusula WHERE
* Eliminadas todas las condiciones WHERE para listar el 100% de estudiantes de todos los cursos y estados.


## [2026-08-11] Inclusión de Participantes Sin Estado (Caso DAVID ALCOCER)
* Agregada condición OR rgs.name IS NULL para preservar a participantes sin estado asignado en Odoo cuando se filtra por región en Grafana.


## [2026-08-11] Integración res_users.custom_state_id en Grafana
* Identificado que el estado en CENIPA se almacena en res_users.custom_state_id; integrada vinculación COALESCE(ru.custom_state_id, rp.state_id) para paridad completa de estados.


## [2026-08-11] Integración FiltroEdad en Consulta Grafana
* Añadida la condición $FiltroEdad calculando la edad con EXTRACT(YEAR FROM AGE(COALESCE(ru.custom_dob, rp.user_dob))).


## [2026-08-11] Corrección de Sintaxis SQL 42601 Grafana
* Sustituido el operador desentrecomillado :raw por la comprobación explícita 'Todos' IN ($FiltroEdad) para evitar errores cerca de la palabra 'de'.


## [2026-08-11] Consulta Nativa Grafana PostgreSQL con FiltroEdad
* Documentada la consulta SQL usando las variables nativas $Curso, $Estado y $FiltroEdad para la fuente de datos PostgreSQL en Grafana.


## [2026-08-11] Solución Error 42601 con :singlequote en Grafana
* Aplicado el formateador ${Curso:singlequote} y ${Estado:singlequote} para obligar a Grafana a entrecomillar los nombres de curso con la palabra 'de'.


## [2026-08-11] Actualización FiltroEdad Multiformato Grafana
* Añadida la condición CASE para mapear la edad en PostgreSQL a rangos (15-30, Jóvenes, 31-50, Adultos, 50+) comparada con ${FiltroEdad:singlequote}.


## [2026-08-11] Integración Total de Variables Dashboard Grafana
* Ajustadas las cláusulas WHERE para adoptar estrictamente la sintaxis de $Curso, $Estado, ${FiltroEdad:raw}, ${participante} y ${cedula} del panel de referencia.


## [2026-08-11] Comparativa de Consultas Grafana (Top 3 vs General)
* Asentadas las diferencias de lógica, filtrado de edad, CTE de participantes y cálculo de notas entre CalculoPromedios y la consulta general.


## [2026-08-11] Corrección Consulta Gráfico Top 3 por Estado
* Incorportadas las correcciones de ru.custom_state_id, course_participants, FiltroEdad, promedio sobre 20 y limpieza de cédula manteniendo la salida Candidato vs Promedio.

## [2026-08-11] Árbol Jerárquico | Módulo custom_quiz_elearning
* Se generó autónomamente el árbol de conocimiento Módulo -> Modelos -> Campos/Métodos para `custom_quiz_elearning`.


## [2026-08-11] Creación de Script XML-RPC y Carga de Plantilla de Proyecto
* Se creó y ejecutó con éxito addons/load_template_xmlrpc.py para estructurar y cargar la Plantilla Oficial: Proyecto de Diplomado con 5 fases, 28 campos dinámicos y tablas compuestas en Odoo mediante el puerto XML-RPC 9069.


## [2026-08-11] Guía de Diagnóstico y Solución para Error de Columna Tras Git Pull
* Se creó context/odoo_module_upgrade_troubleshooting.md documentando la causa raíz del error UndefinedColumn: project_template_id y los comandos para actualizar el módulo custom_quiz_elearning en entornos de Calidad/Producción.


## [2026-08-11] Inclusión de Pestaña Opciones de Selección en Formulario de Columnas Compuestas
* Se añadió el notebook con la pestaña Opciones de Selección (option_ids) en la vista de formulario modal de slide.project.form.composite.column para permitir agregar y gestionar opciones cuando el tipo de columna es Lista Desplegable.


## [2026-08-11] Corrección de Guardado y Carga de Campos Nativas en Form Builder
* Se corrigió en project_form_controller.py la conversión de IDs de campo con try-except y la persistencia de campos nativos de slide.project (fecha, ubicación, 7T, etc.) en submit_form_data y su recuperación en get_form_schema.


## [2026-08-11] Corrección de Enlace de Valores y Filas en Entregables del Proyecto
* Se actualizó la función _compute_filtered_values en slide_project.py usando tuplas Many2many (6, 0, ids) y recomputando automáticamente los entregables al guardar y enviar formularios en project_form_controller.py. También se corrigió el enlace author_id a res.users.


## [2026-08-11] Corrección de Eventos de Selección y Captura de Valores en Formulario Dinámico
* Se añadieron las funciones onSimpleInput y onSimpleSelectionChange en dynamic_project_form.js para actualizar de forma reactiva y directa el objeto state.values[field.id] al interactuar con campos de selección (Sector, Sub-sector, etc.), resolviendo el falso positivo de campos vacíos al enviar a revisión.


## [2026-08-11] Persistencia de Todos los Campos de la Fase para Evaluación del Tutor
* Se modificó submit_form_data en project_form_controller.py para forzar la creación de un registro slide.project.form.value para absolutamente todos los campos no compuestas de la fase activa (incluso si no fueron enviados en el payload). Además, se ajustó display_value en slide_project_form.py para retornar (Sin Respuesta) en casillas vacías.


## [2026-08-11] Corrección de Error TypeError onSimpleSelectionChange en QWeb Template
* Se eliminaron las llamadas t-on-change y t-on-input con funciones flecha en la plantilla QWeb de dynamic_project_form.js que causaban que OWL intentara buscar el método en la variable local del bucle (this_244) en lugar del componente. Se restableció t-model limpio de OWL.


## [2026-08-11] Refinamiento de Validación de Campos Obligatorios y Manejo de Excepciones RPC
* Se ajustó la comprobación de campos requeridos por tipo específico en project_form_controller.py para evitar interferencia de valores por defecto de enteros y flotantes. Asimismo, se mejoró la captura de excepciones en dynamic_project_form.js para reportar el mensaje detallado devuelto por la API.


## [2026-08-11] Formateo de Errores JS y Mantenimiento de Visibilidad del Formulario
* Se creó la función formatErrorMessage en dynamic_project_form.js para convertir objetos de error JSON-RPC en cadenas de texto legibles evitando el texto [object Object]. Además, se mantuvo el formulario visible bajo la alerta de error.


## [2026-08-11] Declaración Independiente de formatErrorMessage e Invalidación de Caché Asset JS
* Se declaró formatErrorMessage como función libre fuera de la clase Componente e incrementó CACHE_BUST_ID en dynamic_project_form.js para evitar errores de contexto this.formatErrorMessage en navegadores con bundles JS en caché.


## [2026-08-11] Delimitación de Regla de Validación de Comentarios Obligatorios en Entregables
* Se modificó write() en SlideProjectDeliverable para condicionar la regla de Comentario obligatorio únicamente cuando la escritura provenga de acciones de corrección del tutor (is_tutor_action), evitando bloqueos ValidationError en guardados y re-cálculos automáticos del estudiante.


## [2026-08-11] Instanciación Automática de Preguntas Faltantes al Computar Entregables
* Se añadió dentro de _compute_filtered_values en slide_project.py la verificación y creación automática de registros slide.project.form.value para cualquier pregunta no respondida de la fase. Esto garantiza que al abrir un entregable existente en el backend aparezcan la totalidad de los campos.


## [2026-08-11] Agregado Fallback de Plantilla y Script de Actualización para Entregables Existentes
* Se añadió en _compute_filtered_values de slide_project.py el fallback a channel_id.project_template_id para proyectos donde form_template_id no estuviese asignado explícitamente, garantizando que el auto-poblado de campos vacíos funcione en todos los entregables. Se proveyó el comando odoo shell para recomputar entregables existentes en producción.


## [2026-08-18] Deploy a producción: Merge develop a main y push remoto
* Se sincronizó la rama develop con main integrando los 30+ commits de formularios dinámicos, cálculo automático de entregables, generación QWeb/PDF, validaciones y soporte XML-RPC.\n* Se incluyeron en el repositorio el diagrama interactivo de integración CENIPA-SIRENA (context/diagrams/cenipa-sirena-integration.html) y el script de seed (addons/seed_data.py).\n* Se ejecutó el push exitoso a origin/main y origin/develop en GitHub.


## [2026-08-18] Carga de Estructura de Proyectos en Producción vía XML-RPC
* Se ejecutó con éxito el script addons/load_template_xmlrpc.py en el servidor de producción (https://plataformaeducativa.cenipa.gob.ve, DB: main, UID: 2827).\n* Se creó y asoció la 'Plantilla Oficial: Proyecto de Diplomado' (ID: 1) al curso 'Programa de Formación Técnica Especializada en Pesca y Acuicultura' (ID: 2).\n* Se generaron las 5 Fases (IDs: 9 al 13), todos los campos dinámicos (28 campos, tablas compuestas, selecciones y sumas calculadas) y el Proyecto Piloto ID 57.


## [2026-08-19] Guía y Script SQL: Generación Masiva de Calificaciones por Promediación
* Se diseñó y documentó el procedimiento SQL transaccional (context/quiz_promediation_sql.md) para generar de forma atómica calificaciones (slide_quiz_grade) e intentos sintéticos proporcionales (slide_quiz_attempt).\n* El algoritmo calcula el promedio individual del estudiante en sus otros quizzes del curso, con fallback al promedio del curso y nota base de 20 pts.


## [2026-08-19] Consulta SQL Dinámica de Promediación para Dashboards de Grafana
* Se añadió a context/quiz_promediation_sql.md la consulta SQL 100% SELECT para paneles y tablas de Grafana.\n* La consulta calcula la promediación personal del estudiante en tiempo real integrando las variables de dashboard ($Curso, $Estado, ${FiltroEdad:raw}, ${participante}, ${cedula}).


## [2026-08-19] Consulta de Escritura SQL en una Sola Sentencia para Grafana
* Se diseñó y documentó en context/quiz_promediation_sql.md una sentencia única de escritura basada en Common Table Expressions (CTEs modificables).\n* Realiza de forma atómica el cálculo de promedios, INSERT en slide_quiz_grade, INSERT en slide_quiz_attempt y UPDATE en slide_slide_partner, retornando el conteo de filas afectadas directamente a Grafana.


## [2026-08-19] Consulta SQL Filtrada por Curso: Diplomado de la Pesca y Acuicultura para Jóvenes
* Se añadió la variante de la consulta SQL acotada estrictamente al curso 'Diplomado de la Pesca y Acuicultura para Jóvenes' en context/quiz_promediation_sql.md.\n* La consulta ejecuta el proceso completo de promediación exclusivamente sobre los participantes y quizzes de este diplomado.


## [2026-08-19] Corrección de Error 42P10 (ON CONFLICT) en Consulta de Promediación
* Se reemplazaron todas las cláusulas ON CONFLICT por validaciones estándar WHERE NOT EXISTS e instrucciones UPDATE separadas en context/quiz_promediation_sql.md.\n* Resuelve el error 42P10 en tablas de Odoo que no poseen índices UNIQUE DDL explícitos en PostgreSQL.


## [2026-08-19] Actualización de Consulta SQL de Promediación con ID 14
* Se fijó el channel_id = 14 en la consulta SQL de context/quiz_promediation_sql.md para apuntar con precisión al curso 'Diplomado de la Pesca y Acuicultura para Jóvenes'.


## [2026-08-19] Filtro de Lecciones por Prefijo 'FI' en Consulta de Promediación
* Se acotó la selección de quizzes a aquellos con nombre iniciando en 'FI' (Fase I / Módulo FI) para el curso ID 14 en context/quiz_promediation_sql.md.


## [2026-08-19] Ajuste de Filtro Exacto 'FI - %' para Lecciones Fase I
* Se estandarizó el filtro de nombres de lecciones a ss.name ILIKE 'FI - %' en context/quiz_promediation_sql.md para el curso ID 14.


## [2026-08-19] Optimización de Alta Velocidad (Solución a Timeout 504 en Grafana)
* Se reescribió la consulta de promediación reemplazando subconsultas correlacionadas por DISTINCT ON y Hash Anti-Joins en context/quiz_promediation_sql.md.\n* Reduce la complejidad de O(N*M) a O(N+M), eliminando el Gateway Timeout 504 en Grafana.


## [2026-08-19] Ejecución Exitosa de Promediación Masiva en Producción (1,104 Calificaciones, 22,080 Intentos)
* Se ejecutó exitosamente la consulta de promediación ultra-optimizada en producción para el curso 'Diplomado de la Pesca y Acuicultura para Jóvenes' (ID: 14) en las lecciones 'FI - %'.\n* Resultados generados de forma atómica: 1,104 calificaciones en slide_quiz_grade, 22,080 intentos de preguntas con respuestas proporcionales en slide_quiz_attempt, y 1,104 lecciones marcadas como completadas en slide_slide_partner.

## [2026-08-23] Árbol Jerárquico | Módulo custom_quiz_elearning
* Se generó autónomamente el árbol de conocimiento Módulo -> Modelos -> Campos/Métodos para `custom_quiz_elearning`.


## [2026-08-23] Optimización de rendimiento en código Python y QWeb (Batching y eliminación de N+1)
* Se optimizaron los métodos computados en slide_channel_partner.py (_compute_academic_data, _compute_academic_record_ids) y slide_slide.py (_compute_is_locked_by_sequence, _compute_user_attempts_count, _compute_user_grade) transformando consultas de búsqueda individual en bucles a consultas por lotes (batching con diccionarios O(1)). Se añadió loading=lazy en plantillas QWeb.


## [2026-08-23] Rediseño Institucional QWeb CENIPA y Optimización de Layout
* Aplicación del sistema de diseño CENIPA (Ocean Spectrum) en web_drivers.elearning_template con banner institucional en degradado marino, buscador con Glassmorphism, espaciado generoso (padding/margins) y tarjetas de cursos responsivas con hover-lift y rendimiento ultra ligero.


## [2026-08-23] Homologación de Estilos Visuales del Portal CENIPA en Inicio
* Se homologaron los componentes de inicio (web_drivers.elearning_template) con el diseño oficial del portal (custom_portal_courses.xml), incorporando paleta azul marino #0b2d4b, acentos dorados #F79E1B, cenipa-card con cenipa-shape-overlay y botones institucionales cenipa-btn-bottom.


## [2026-08-23] Integración del Sistema de Diseño Visual de app_cenipa en Vista Inicio
* Se extrajeron los tokens y componentes de /home/cfuentesdev/Documentos/odoo-cenipa/app_cenipa (Tipografía Outfit, Paleta Abyss Navy #0b1929, Cyan Primary #00b4d8, Slate 100 #f8fafc, OceanicGlassCard y CenipaButton) y se implementaron en templates.xml.


## [2026-08-23] Optimización de Tarjetas de Cursos: Remoción de Descripción
* Se retiró el párrafo de descripción de las tarjetas en templates.xml para eliminar espacios vacíos irregulares y lograr tarjetas compactas, homogéneas y elegantes.


## [2026-08-23] Separación Explícita de Botones de Categorías
* Se añadieron márgenes explícitos de 12px (margin-right y margin-bottom) y display inline-block a .cenipa-glass-pill para garantizar separación visual adecuada entre pastillas de categoría.


## [2026-08-23] Implementación de Carrusel Superior de Banners en Inicio
* Se integró un carrusel moderno (id: cenipaHomeCarousel) en la parte superior con transición suave, indicadores redondeados, overlay de degradado institucional para textos y botones flotantes con efecto glassmorphism.


## [2026-08-23] Habilitación de Contenedor Editable oe_structure Superior e Inferior
* Se incorporaron zonas editables nativas de Odoo (<div class='oe_structure oe_empty' id='oe_structure_cenipa_top'/>) para permitir arrastrar y soltar snippets de Odoo (carruseles, banners, galerías) directamente desde el editor visual sin conflictos con la plantilla.


## [2026-08-23] Restauración de Galería de Imágenes s_image_gallery con XML Válido
* Se restauró la sección oficial s_image_gallery (id: slideshow_1774898736945) con estructura XML completa (<odoo><template>), envoltorios correctos y referencias a imágenes limpias en lugar de Base64 para prevenir errores de compilación y lentitud.


## [2026-08-23] Carrusel Full-Width a Pantalla Completa y Estilización Glassmorphism
* Se adaptó el carrusel de imágenes (id: slideshow_1787537539807) para ocupar el 100% del ancho de la pantalla (full-width 100vw/w-100), con altura responsive (620px/440px/300px), botones de navegación flotantes con efecto glassmorphism, degradado oceanic y miniaturas optimizadas con URLs de Odoo limpias.


## [2026-08-23] Ajuste de Altura Relativa del Carrusel (60vh PC / 90vh Móvil)
* Se ajustaron las proporciones de altura del carrusel a 60vh (60% de la altura del viewport) en pantallas de escritorio/PC y 90vh (90% de la altura del viewport) en dispositivos móviles y teléfonos.


## [2026-08-23] Sincronización de Estilos de Carrusel y Separación de Vista Heredada
* Se configuraron los estilos CSS del carrusel (60vh en PC / 90vh en móviles, controles circulares glassmorphism, full-width) en la plantilla base templates.xml, manteniendo la dropzone oe_structure_cenipa_top limpia para ser inyectada desde la vista heredada por xpath.


## [2026-08-23] Refuerzo de Especificidad CSS para Altura de Carrusel (60vh / 90vh)
* Se aplicó regla de especificidad máxima en toda la cascada del snippet s_image_gallery (.container-fluid, .carousel, .carousel-inner, .carousel-item, img) para asegurar que respete 60vh en PC y 90vh en móviles.


## [2026-08-24] Optimización de Vistas QWeb y Respaldo XML-RPC en Producción
* Se realizó conexión segura vía XML-RPC a producción con respaldo previo de 114 vistas en JSON. Se actualizaron las plantillas website_slides.course_main, course_sidebar y el footer institucional. Se eliminaron bloques oe_structure que causaban 'view is undefined' y se regeneró la caché de assets en ir.attachment.


## [2026-08-24] Restablecimiento de Estilos Originales en Lista de Contenido del Curso
* Se eliminaron los estilos CSS personalizados aplicados a la lista de lecciones y módulos (o_wslides_slides_list) en la vista website_slides.course_main, retornando al diseño estándar nativo de Odoo solicitado por el usuario.


## [2026-08-24] Regeneración y Verificación Exitosa de Asset Bundles HTTP 200
* Se invalidaron las cachés internas de QWeb y el servidor Odoo recompiló todos los bundles JS y CSS (assets_common, assets_frontend, assets_wysiwyg). Todas las dependencias HTTP y las páginas de cursos responden con código 200 OK.


## [2026-08-24] Limpieza de Botones Manuales 'Ver más' en Descripciones de Cursos
* Se detectaron e higienizaron 5 cursos (IDs 2, 3, 4, 5, 7) que contenían etiquetas manuales <button id='verMasBtn'>Ver más</button> y clases 'parrafos-ocultos' insertadas en el campo description. Se removieron todas las etiquetas residuales dejando el texto limpio y controlado por el script unificado de la plantilla.


## [2026-08-24] Depuración y Eliminación de 41 Vistas Huérfanas con Herencias Rotas
* Se realizó un escaneo profundo del árbol de herencias de ir.ui.view. Se detectaron y eliminaron 41 vistas huérfanas cuyos padres habían sido eliminados en la base de datos (incluyendo clones COW antiguos de course_main y headers). Esto resolvió definitivamente el error 'view is undefined' en el editor Ace de Odoo.


## [2026-08-24] Eliminación de Script Duplicado en website.custom_code_footer
* Se descubrió que en la tabla website (campo custom_code_footer) existía un script JavaScript global que inyectaba un botón no estilizado 'verMasBtn' / 'Ver menos' en el párrafo 4 de cualquier contenedor-dinámico. Se purgó dicho código personalizado, eliminando la duplicidad y los botones huérfanos.


## [2026-08-24] Vinculación de XML-IDs Primarios para Vistas COW de Sitio Web
* Se identificó que el Editor Ace de Odoo buscaba xml_id coincidente con la clave del recurso. Se asociaron las entradas de ir.model.data directamente a las vistas activas del sitio web 1 (1975, 2017, 1979, 1978, 2056, 2096, 2095, 2037) y se sincronizó el arch de la vista 1975, eliminando definitivamente la excepción 'view is undefined'.


## [2026-08-24] Optimización Responsive del Carrusel de Cursos para Dispositivos Móviles
* Se ajustaron los estilos CSS del carrusel de la página de inicio (website_slides.courses_home). Se redujo la altura forzada en móviles de 80vh a 240px proporcional, eliminando el espacio en blanco vacío superior y corrigiendo el tamaño de tipografía para evitar desbordamientos de texto en smartphones.


## [2026-08-24] Corrección de Espacio en Blanco en Móvil en Plantilla elearning_template
* Se identificó que en la vista 2489 (oe_structure_cenipa_top) el carrusel de la página de inicio personalizada tenía un estilo forzado de 90vh en móviles, causando un gran hueco vacío blanco antes del bloque de búsqueda. Se ajustó a una altura proporcional (240px) con padding responsive en la vista 2027.

## [2026-08-24] Árbol Jerárquico | Módulo custom_quiz_elearning
* Se generó autónomamente el árbol de conocimiento Módulo -> Modelos -> Campos/Métodos para `custom_quiz_elearning`.


## [2026-08-24] Implementación del Portal del Estudiante y Gestión de Documentos Probatorios
* Se desarrollaron los modelos cenipa.student.document.type y cenipa.student.document, la extensión de res.partner con perfil académico, el controlador web CenipaStudentPortal (/my/student/profile, /my/student/upload_document, /my/student/delete_document) con soporte drag & drop asíncrono y las vistas de portal y administración backend en custom_quiz_elearning.


## [2026-08-24] Integración de Banner Directo de Acceso al Espacio Estudiantil en /my
* Se incorporó un Hero Banner interactivo en custom_portal_my_home_courses con enlace directo a /my/student/profile, se redirigió /my/account al panel del estudiante y se modernizaron las tarjetas de cursos en el portal principal.


## [2026-08-24] Corrección de Formato CSV en ir.model.access.csv
* Se eliminaron líneas de comentarios (#) y espacios en blanco de ir.model.access.csv que provocaban IndexError en el parser convert_csv_import de Odoo durante la carga del módulo.


## [2026-08-24] Rediseño Visual Premium del Perfil Estudiantil y Formulario de Datos
* Se organizó el formulario de datos personales en 4 secciones estructuradas (Identificación, Contacto y Ubicación, Perfil Académico e Institucional, Contacto de Emergencia), se mejoró el alineamiento responsive de inputs y selectores, se refinó la barra de pestañas segmented y se añadió el botón de guardado con micro-interacción y gradiente cian.


## [2026-08-24] Inclusión de 4 Nombres Separados y Ente de Adscripción en el Perfil Estudiantil
* Se incorporaron los campos cenipa_first_name, cenipa_middle_name, cenipa_last_name y cenipa_second_last_name con cálculo y sincronización de name completo, y el selector desplegable de cenipa_ente_adscripcion (MPPPA, INSOPESCA, CORPESCA, FONPESCA, CENIPA, PESCALBA, Juventud Pesquera, CONPPA, etc.) en res.partner, el controlador y las plantillas web.


## [2026-08-24] Corrección de QWebException en Selector de Ente de Adscripción
* Se eliminó la invocación a la función Python getattr() dentro de la plantilla QWeb portal_my_student_profile que producía TypeError: 'NoneType' object is not callable en Odoo 15.


## [2026-08-24] Selector de Parroquias Dinámico por Estado y Opciones de Ente desde web_drivers
* Se integró el selector dependiente de Parroquias (res.country.parish) filtrado automáticamente por Estado en la sección de Contacto y Ubicación, y se dinamizó el listado de opciones de Ente de Adscripción leyendo directamente la configuración de Selection de web_drivers/res.partner/res.users.


## [2026-08-24] Corrección de Cambio de Pestañas en el Perfil Estudiantil
* Se incorporó un controlador JavaScript nativo (tab switcher) para garantizar la activación inmediata e independiente de Bootstrap de las pestañas Datos Personales, Recaudos y Documentos y Mis Cursos y Notas, soportando navegación por hash y clics dinámicos.


## [2026-08-24] Integración de Municipio y Reutilización de Campos Nativos de web_drivers
* Se incorporó el selector de Municipio (res.country.municipality) con filtrado en cascada Estado -> Municipio -> Parroquia, reutilizando directamente los campos nativos user_municipality_id y user_parish_id de web_drivers para evitar duplicidad de columnas en base de datos.


## [2026-08-24] Corrección de Ajuste y Alineación en Badges de Recaudos
* Se corrigió el desbordamiento de texto (nowrap) y flex layout en las insignias de estado de las tarjetas de recaudos estudiantiles (Pendiente, En Revisión, Aprobado, Rechazado) optimizando el padding y alineación responsive.


## [2026-08-24] Vista de Boletín y Desglose de Calificaciones por Curso
* Se implementó en la pestaña Mis Cursos y Notas el cálculo de promedio general por curso sobre 20 pts, estadísticas de quizzes evaluados y un modal interactivo con el desglose completo de evaluaciones, notas, intentos, fechas y estado de proyectos formativos.


## [2026-08-24] Corrección de Subida Multipart y Respuestas JSON en Recaudos
* Se corrigió el endpoint /my/student/upload_document para capturar archivos desde request.httprequest.files, codificar los adjuntos en base64 ascii, asegurar retornos JSON estrictos con Content-Type application/json y capturar tokens CSRF en el cliente.


## [2026-08-24] Corrección de Relación en Búsqueda de Proyectos Formativos
* Se corrigió la búsqueda de proyectos en el portal estudiantil utilizando cp.project_ids y los campos relacionales leader_id y participant_ids de slide.channel.partner en lugar del campo inexistente partner_id en slide.project.


## [2026-08-24] Corrección de Reglas de Seguridad Record Rules Regionales
* Se corrigió la expresión Python domain_force en security.xml sustituyendo la concatenación frágil [user.custom_state_id.id] + ... por la sintaxis ORM nativa (user.custom_state_id | user.secondary_state_ids).ids y añadiendo coincidencia con partner_id.state_id.


## [2026-08-24] Rediseño Premium de Tarjetas de Cursos CENIPA
* Se rediseñaron integralmente las tarjetas de cursos en el portal estudiantil aplicando el CENIPA Design System: cabecera limpia con thumbnails de 78px, insignias superiores de estado y promedio, barra de progreso oceánica estilizada, banda métrica de 3 columnas balanceadas y botones simétricos (soft cyan y degradado oceánico).


## [2026-08-24] Ajuste de Margen y Separación Vertical entre Tarjetas de Cursos
* Se añadió margen inferior de 1.5rem en cenipa-course-card y clase mb-3 en el contenedor de columnas para garantizar una separación fluida y evitar solapamiento visual entre cursos apilados.


## [2026-08-24] Rediseño Premium del Boletín de Calificaciones
* Se rediseñó exhaustivamente el modal de boletín de calificaciones con el CENIPA Design System: cabecera institucional con botón de cierre estilizado, 3 tarjetas de resumen académico coloreadas (Promedio, Quizzes, Avance), insignias de notas suaves verdes/rojas con iconos descriptivos, insignias de estatus con sombra y botón para imprimir/descargar boletín.


## [2026-08-24] Cálculo Dinámico de Progreso del Curso y Ajuste del Pie del Modal
* Se solucionó el cálculo de progreso académico en portal_student.py combinando cp.completion con el porcentaje de evaluaciones y quizzes completados (evitando que quede en 0% cuando el estudiante ya rindió todas sus evaluaciones) y se retiró el botón de impresión del modal de boletín.


## [2026-08-24] Corrección de Campo is_category en Slide para Odoo 18
* Se corrigió la referencia al campo booleano is_category en lugar del antiguo slide_category en portal_student.py para el conteo y cálculo preciso del total de lecciones de un curso.


## [2026-08-24] Transformación de Cabecera Hero a Colores Claros (CENIPA Light Theme)
* Se rediseñó la cabecera hero del perfil estudiantil y las pestañas de navegación con una paleta clara y luminosa (#ffffff, #f0fdfa, #f0f9ff, #e0f2fe), chips de estadísticas con fondos blancos/esmeralda y tipografía en tonos Abyss Navy y Slate.


## [2026-08-24] Soporte de Descarga Directa de Recaudos y Documentos Estudiantiles
* Se añadió el método action_download_document en cenipa.student.document y botones de descarga directa en la cabecera, stat button y pestaña de vista previa del formulario de validación administrativa para solventar problemas de renderizado en navegador de archivos o imágenes.


## [2026-08-24] Corrección de Atributo required en Vista Formulario de Recaudos
* Se eliminó el atributo required con expresión dinámica en el campo rejection_reason de la vista view_cenipa_student_document_form para evitar el NameError en Odoo 18, manteniendo la validación estricta a nivel de modelo en action_reject.


## [2026-08-24] Compatibilidad de Atributos de Visibilidad en Vista de Recaudos
* Se adaptaron los atributos de visibilidad en view_cenipa_student_document_form utilizando states y attrs con dominios de tuplas estándar para garantizar compatibilidad con la versión del servidor.


## [2026-08-24] Limpieza de Advertencias (Warnings) en Vista de Recaudos y Modelos
* Se añadió el atributo title al icono FontAwesome en student_document_views.xml y se eliminó la definición redundante de selection en el campo related partner_sexo de web_drivers/models.py.


## [2026-08-24] Sincronización y Blindaje de Vistas Inherit Frente a Actualizaciones
* Se auditaron y limpiaron las vistas duplicadas COW (Copy-On-Write) en base de datos para que todas las plantillas heredadas (portal_my_home_student_profile, custom_portal_my_home_courses, course_main_inherit_project, etc.) se resuelvan directamente desde los archivos XML maestros, garantizando que futuras actualizaciones con odoo -u nunca se pierdan.


## [2026-08-24] Optimización de Concurrencia de Video y Sanitización de Financiamiento
* Se aplicó incremento atómico SQL directo en slide.video.interaction para evitar bloqueos por transacciones concurrentes (could not serialize access) y se adaptó funding_source como selector con sanitización estricta en el controlador para prevenir errores de validación Selection.


## [2026-08-24] Soporte HTTP para Ruta /slides/channel/join
* Se añadió un manejador HTTP en controllers/main.py para permitir que /slides/channel/join reciba tanto llamadas JSON-RPC (AJAX) como peticiones directas HTTP GET/POST, evitando excepciones 400 BadRequest y redireccionando limpiamente al curso.


## [2026-08-24] Corrección de Conteo de Evaluaciones Superadas en Portal de Cursos
* Se corrigió el cálculo de 'total_quizzes' y 'completed_quizzes' en views/custom_portal_courses.xml y controllers/portal_student.py. Ahora se filtran estrictamente las lecciones vigentes (is_published=True, active=True, is_category=False, question_ids), evitando contar lecciones despublicadas o lecciones archivadas históricas que provocaban discrepancias como 11/10 o 9/10.

## [2026-08-25] Árbol Jerárquico | Módulo custom_quiz_elearning
* Se generó autónomamente el árbol de conocimiento Módulo -> Modelos -> Campos/Métodos para `custom_quiz_elearning`.


## [2026-08-25] E-learning & Cursos | Campo y Visualización de Horas Académicas
* Se agregó el campo academic_hours (Integer) con etiqueta 'Horas Académicas' en el modelo slide.channel.
* Se extendió la vista de formulario slide.channel (view_slide_channel_form_inherit_academic_hours) para permitir su configuración en el backend de Odoo.
* Se actualizó la plantilla de tarjetas de cursos del Website (web_drivers/views/templates.xml) para mostrar las 'Horas Académicas' asignadas en lugar del total_time calculado.
* Se actualizaron los extractores AST y fichas Diátaxis correspondientes en context/.


## [2026-08-25] E-learning & Website | Visualización de Horas Académicas en Sidebar del Curso
* Se extendió website_slides.course_sidebar para reemplazar la fila de Duración con la etiqueta 'Horas Académicas' y su valor asignado al curso.
* Se mantuvo fallback a duración calculada de lecciones si no se asignaron horas académicas.


## [2026-08-25] Fix | Herencia de Plantilla en website_slides.course_join
* Se corrigió la herencia de plantilla para el reemplazo de la fila total_time/academic_hours, asignando el inherit_id hacia 'website_slides.course_join' en lugar de 'website_slides.course_sidebar'.


## [2026-08-25] Fix | Selector XPath para Fila de Horas Académicas en Sidebar
* Se unificó la herencia en 'website_slides.course_sidebar' utilizando el selector XPath flexible '//tr[contains(@t-if, 'total_time') or .//i[contains(@class, 'fa-clock')]]' para compatibilidad con Odoo 18.


## [2026-08-25] Fix | Selector XPath Directo //table en custom_course_sidebar
* Se reemplazó el selector sobre tr por el selector unívoco //table en website_slides.course_sidebar para garantizar compatibilidad total con el validador de vistas de Odoo 18.


## [2026-08-25] Fix | RTE Widget Assertion en Celda TD de last_publish_date
* Se envolvió el t-field con widget date dentro de una etiqueta span interna en la celda td para cumplir con las restricciones del editor web (RTE) de Odoo 18.


## [2026-08-26] Fix | Campo write_date en tabla de metadatos de slide.channel
* Se corrigió la referencia del campo de fecha en el modelo slide.channel cambiando last_publish_date por write_date en la plantilla custom_course_sidebar.


## [2026-08-26] Diseño | Restauración Completa de Tarjeta Lateral de Curso CENIPA
* Se restauró el diseño oficial de la tarjeta lateral del curso con badges píldora, botón gradiente 'Continuar Curso', barra de progreso, iconos redondeados con colores temáticos e integración de Horas Académicas.


## [2026-08-26] Fix | Botón Unirse a Curso con RPC nativo o_wslides_js_course_join_link
* Se corrigió el botón de unirse a cursos públicos en la barra lateral para utilizar el manejador JS nativo o_wslides_js_course_join_link y atributos data-channel-id/data-channel-enroll en lugar de una URL GET estática inexistente.


## [2026-08-26] Fix | Eliminar conflicto HTTP en /slides/channel/join
* Se eliminó el método slide_channel_join_http con type='http' que entraba en conflicto con el controlador nativo JSON-RPC de Odoo website_slides.


## [2026-08-28] Auditoría del Sistema de Certificados (custom_certificate & auto_certification)
* Auditoría exhaustiva del flujo de generación de certificados, plantillas QWeb custom_1 y custom_2, hooks de auto-certificación, inconsistencias de cédula de identidad y errores estructurales de paginación HTML/CSS.

## [2026-08-28] Árbol Jerárquico | Módulo custom_certificate
* Se generó autónomamente el árbol de conocimiento Módulo -> Modelos -> Campos/Métodos para `custom_certificate`.

## [2026-08-28] Árbol Jerárquico | Módulo auto_certification
* Se generó autónomamente el árbol de conocimiento Módulo -> Modelos -> Campos/Métodos para `auto_certification`.


## [2026-08-28] E-learning & Certificados | Implementación de Plantilla 'Certificaciones Contenido' y Actualización de Layouts
* 1. Se renombró la selección custom_2 a 'Certificación Curso' y se agregó custom_3 como 'Certificaciones Contenido' en survey.survey.\n2. Se implementó la nueva plantilla QWeb report_certificate_custom_3_document con soporte de nombre dinámico de curso y lecciones temáticas en el reverso.\n3. Se corrigieron los saltos de página (page-two) y la extracción de cédula de identidad estudiantil (cenipa_id_card/vat) en todas las plantillas.\n4. Se eliminó la duplicidad de métodos en slide_channel.py.


## [2026-08-28] E-learning & Certificados | Ajuste Plantilla 'Certificaciones Contenido' (Página Única)
* Se retiró la segunda página (reverso de contenidos) de la plantilla report_certificate_custom_3_document, dejando el certificado en formato de página única.


## [2026-08-28] E-learning & Certificados | Plantilla 'Certificación Curso' Dinámica (custom_4) y Renombrado de Plantilla 2
* 1. Se renombró la plantilla 2 (custom_2) a 'Taller Formativo Ordenamiento Pesquero'.\n2. Se creó la plantilla 4 (custom_4) como 'Certificación Curso', la cual extrae dinámicamente el nombre del curso desde el canal (slide.channel) o encuesta (survey.survey).\n3. Se integró el despachador QWeb para report_certificate_custom_4_document en formato de página única.


## [2026-08-28] Diagnóstico y Troubleshooting | Carga de Material de Apoyo (Slide ID 625)
* Se analizó el motivo por el cual los participantes no pueden visualizar el material de apoyo 625: bloqueo por prelación restrict_sequence, redirección en slide_view, visibilidad de ir.attachment y desalineación de secuencias.


## [2026-08-28] E-learning & Diagnóstico | Auditoría y Reparación Masiva de Documentos y Materiales de Apoyo
* 1. Se auditaron 170 lecciones tipo documento/material de apoyo en toda la plataforma.\n2. Se repararon y crearon 49 registros en ir.attachment con public=True para permitir la visualización y descarga fluida a más de 400 participantes.\n3. Se detectaron 120 lecciones vacías (0.0 KB) en el Diplomado de Producción que no tienen PDF asociado.


## [2026-08-29] Documentación: Plantilla Oficial y Formato Base de Proyectos
* Verificación y documentación exhaustiva del formato base de proyectos (slide.project), las 5 fases dinámicas de la 'Plantilla Oficial: Proyecto de Diplomado', matrices de datos, sumatorias y ciclo de vida de entregables.


## [2026-08-29] Actualización: Plantilla Oficial con Tablas y Sumatorias Reactivas
* Actualización de load_template_xmlrpc.py, seed_project_structure.py y project_template_specification.md incorporando tabla de Objetivos Específicos (auto_sequence OE-{0}), enlaces correlativos en finanzas y gastos, sumatoria horizontal en distribución financiera y multiplicación automática (computed_multiply) en desglose de gastos.


## [2026-08-29] Grafana | Paneles y Gráficos Oficiales del Diplomado
* 1. Se diseñaron y optimizaron las consultas SQL en PostgreSQL para extraer: Cantidad de Estudiantes por Fase (Fase 1, Fase 2, Fase EPS clasificados en Inactivo, En Proceso, Terminado) y Estudiantes a Nivel Nacional (distribución por estados venezolanos).
* 2. Se documentó la configuración de paneles nativos de Grafana (Bar Chart vertical y horizontal) y la variante de cascada idéntica con el plugin Apache ECharts en context/grafana_diplomado_dashboard_guide.md.
* 3. Se generó el modelo JSON completo del dashboard importable en context/dashboards/grafana_diplomado_jovenes.json con variables de curso dinámicas y tarjetas KPI de resumen.


## [2026-08-29] Grafana | Incorporación de Filtros Dinámicos (Variables) en Queries del Diplomado
* 1. Se integraron las variables de plantilla de Grafana (, , , , ) y la lógica lateral con las clases exactas de las 3 fases (FI, FII, FEPS).
* 2. Se actualizó el modelo de salida para soportar tanto la secuencia lineal de 9 barras como la matriz de fases agrupadas.
* 3. Se sincronizaron context/grafana_diplomado_dashboard_guide.md y context/dashboards/grafana_diplomado_jovenes.json.


## [2026-08-29] Grafana | Ordenamiento Territorial Alfabético Z-A
* 1. Se ajustó el ordenamiento de la consulta de distribución nacional por estados a 'ORDER BY "Estado" DESC' (de la Z a la A) para replicar la visualización del eje vertical.
* 2. Se sincronizaron context/grafana_diplomado_dashboard_guide.md y context/dashboards/grafana_diplomado_jovenes.json.

## [2026-09-07] Árbol Jerárquico | Módulo custom_quiz_elearning
* Se generó autónomamente el árbol de conocimiento Módulo -> Modelos -> Campos/Métodos para `custom_quiz_elearning`.


## [2026-09-07] Fix TypeError NewId en ordenamiento de contenidos slide.slide
* Se corrigió la excepción TypeError en Python 3 ('<' not supported between instances of 'NewId' and 'NewId') al añadir o editar contenidos/secciones en cursos eLearning. Se implementó la función auxiliar _slide_sort_key en slide_slide.py garantizando tuplas de enteros comparables y estabilidad Timsort, y se filtraron IDs numéricos en consultas ORM por lotes de intentos y calificaciones.

## [2026-09-14] Árbol Jerárquico | Módulo custom_quiz_elearning
* Se generó autónomamente el árbol de conocimiento Módulo -> Modelos -> Campos/Métodos para `custom_quiz_elearning`.


## [2026-09-14] Auditoría Profunda y Blindaje del Módulo de Proyectos
* Auditoría exhaustiva del subsistema de Proyectos (slide.project) en custom_quiz_elearning. Se corrigió el dominio inválido en SlideProjectDeliverable.phase_id mediante project_template_id; se blindó el control de acceso en ProjectFormController restringiendo operaciones a miembros legítimos del proyecto; se solventó la visualización y persistencia de columnas computadas (computed_sum_horizontal, computed_multiply, computed_sum_table); se corrigió el formateo regex de auto-secuencias con padding {0:02d}; y se unificó el fallback de plantillas en el reporte QWeb-PDF APA.


## [2026-09-15] Diseño e Implementación de Gráficos y Dashboard de Grafana para Módulo de Proyectos
* Generación completa de especificación técnica, consultas SQL en PostgreSQL transaccionales optimizadas con variables de plantilla de Grafana ($Curso, $Estado, $Fase, $FuenteFinanciamiento, $BuscarProyecto), métricas KPI, paneles Bar Chart (avance de proyectos por fases y distribución nacional), Pie/Donut Chart (Plan de la Patria 7T y fuentes de financiamiento), Stacked Bar Chart (estatus de entregables), rendimiento de tutores y matriz de auditoría. Se creó el modelo exportable context/dashboards/grafana_modulo_proyectos.json y la guía context/grafana_proyectos_dashboard_guide.md con 100% conectividad en el linter del wiki.

## [2026-09-20] Árbol Jerárquico | Módulo custom_quiz_elearning
* Se generó autónomamente el árbol de conocimiento Módulo -> Modelos -> Campos/Métodos para `custom_quiz_elearning`.


## [2026-09-20] Implementación de Entrega Continua de Fases sin Prelación de Bloqueo
* Se implementó el campo continuous_delivery_mode en slide.channel para permitir que los participantes avancen y entreguen todas las fases de sus proyectos sin depender de la aprobación secuencial previa de tutores. En el frontend se incorporó una barra selectora superior de fases en dynamic_project_form.js que permite conmutar entre Fases I a V y cargar datos concurrentemente. En el backend (project_form_controller.py), submit_deliverable valida y registra cada entregable en estado 'delivered' preservando el rigor académico y la evaluación humana por tutores sin auto-aprobación.

## [2026-09-22] Árbol Jerárquico | Módulo custom_quiz_elearning
* Se generó autónomamente el árbol de conocimiento Módulo -> Modelos -> Campos/Métodos para `custom_quiz_elearning`.


## [2026-09-22] Corrección UndefinedColumn en slide_project_deliverable.project_template_id
* Se eliminó el parámetro store=True en el campo project_template_id del modelo slide.project.deliverable (addons/custom_quiz_elearning/models/slide_project.py). Al ser un campo relacional para filtrado en memoria (domain de fases), no requiere persistencia física en PostgreSQL, eliminando la excepción psycopg2.errors.UndefinedColumn sin necesidad de alterar el esquema de base de datos.


## [2026-09-22] Desbloqueo de acceso /web y calibración de Nginx en Plataforma Educativa
* Se eliminó la restricción arbitraria en config/nginx/nginx.conf que forzaba status 403 en /web y /web/session/authenticate desde plataformaeducativa.cenipa.gob.ve.\n* Se configuraron los rangos de proxies de confianza (127.0.0.1, 10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16) en config/nginx/trusted-proxies.conf para extraer la IP real de clientes desde X-Forwarded-For.\n* Se calibró el Rate Limiting a 20r/m con burst=10 en rutas de autenticación para evitar bloqueos por reintentos legítimos.\n* En addons/web_drivers/models/security.py se removió la expulsión arbitraria de usuarios internos en _check_credentials y _dispatch, manteniendo la sanitización de trazas JSON-RPC.\n* Se actualizaron los tests unitarios y HTTP en addons/web_drivers/tests/test_security.py, tests/test_security_http.py y tests/test_session_boundary.py.

## [2026-09-25] Árbol Jerárquico | Módulo custom_quiz_elearning
* Se generó autónomamente el árbol de conocimiento Módulo -> Modelos -> Campos/Métodos para `custom_quiz_elearning`.

## [2026-09-25] Árbol Jerárquico | Módulo web_drivers
* Se generó autónomamente el árbol de conocimiento Módulo -> Modelos -> Campos/Métodos para `web_drivers`.


## [2026-09-25] Resolución de excepciones UndefinedColumn y ValidationError en formularios de proyectos CENIPA
* 1. Se convirtió project_template_id en slide.project.deliverable en un campo Many2one computado en memoria con store=False y fallback a channel_id, previniendo sentencias SQL UPDATE erróneas en PostgreSQL sin importar el estado del esquema físico.\n2. Se robusteció el validador _validate_form_data en ProjectFormController para soportar fallback automático de plantilla, tolerancia a celdas vacías o booleanas (False/false), soporte de opciones de selección tanto por ID como por nombre, y sanitización de montos monetarios con coma decimal.\n3. Se ajustó validation.py para permitir saltos de línea y tabuladores en campos de texto libre y comas en campos numéricos.\n4. En dynamic_project_form.js se mejoró la captura y formateo de excepciones RPC para presentar mensajes descriptivos y limpios al usuario sin volcar JSONs crudos.\n5. Se documentaron los comandos SQL ALTER TABLE y odoo -u requeridos para servidores de calidad y producción.


## [2026-09-25] Corrección de Enlace Reactivo y Persistencia de Inputs y Seleccionables en Formulario Dinámico
* Se implementó el método onSimpleFieldChange y _preparePayloads en DynamicProjectForm (dynamic_project_form.js) con t-att-value, t-on-input y t-on-change explícitos para campos char, text, integer, float y selection, sustituyendo la directiva t-model que no actualizaba reactivamente propiedades indexadas dinámicamente en bucles t-foreach de OWL 2. Además, se normalizó la sanitización e inicialización de valores en get_form_schema dentro de project_form_controller.py evitando nulos y asegurando la persistencia y despliegue íntegro en slide.project.deliverable.


## [2026-09-26] Documentación y Cierre de Issue #38 (Motor de Formularios Dinámicos de Proyectos)
* Se redactó exhaustivamente la especificación del motor dinámico de formularios y tablas compuestas para Proyectos en Elearning en el Issue #38 de GitHub, marcando todas las tareas como completadas y cerrándolo como Done.

## [2026-09-29] Árbol Jerárquico | Módulo custom_quiz_elearning
* Se generó autónomamente el árbol de conocimiento Módulo -> Modelos -> Campos/Métodos para `custom_quiz_elearning`.


## [2026-09-29] Corrección de Incompatibilidad ORM Odoo 15 y Logger en track_video_time
* Se corrigió AttributeError: 'slide.video.interaction' object has no attribute 'invalidate_recordset' en track_video_time implementando invalidación polimórfica (hasattr 'invalidate_recordset' para Odoo 16+ y 'invalidate_cache' para Odoo 15). Se importó 'logging' y se inicializó '_logger = logging.getLogger(__name__)' en addons/custom_quiz_elearning/controllers/main.py, eliminando la excepción secundaria NameError: name '_logger' is not defined.


## [2026-09-29] Blindaje Defensivo contra CacheMiss en slide.project.form.template(2,).phase_ids
* Se eliminó el error odoo.exceptions.CacheMiss: 'slide.project.form.template(2,).phase_ids' causado por referencias huérfanas en form_template_id / project_template_id (plantilla 2 inexistente en BD). Se aplicó resolución defensiva con .exists() y auto-sanación de plantillas huérfanas en project_form_controller.py y slide_project.py. Se añadió ondelete='set null' en modelos ORM y se blindaron las vistas QWeb website_slides_project.xml y slide_project_report.xml para evitar iteraciones sobre recordsets inexistentes.


## [2026-09-29] Análisis Técnico y Arquitectónico del Ecosistema REDINPESCA
* Se analizó integralmente el módulo 'cenipa_redinpesca' y sus módulos satélites ('cenipa_actividades_redinpesca' y 'cenipa_redinpesca_sirena'). Se documentaron en context/analisis_modulo_redinpesca.md los esquemas ORM de res.partner y curriculum_models, el motor dinámico EAV de caracterización productiva, el subsistema de verificación documental, los flujos web de registro y portal, la capa geoespacial (Leaflet, ArcGIS, GeoJSON) y las políticas de seguridad (Record Rules de portal e inmutabilidad SIRENA).

## [2026-09-29] Árbol Jerárquico | Módulo web_drivers
* Se generó autónomamente el árbol de conocimiento Módulo -> Modelos -> Campos/Métodos para `web_drivers`.


## [2026-09-29] Onboarding Rápido y Gatekeeper de Ficha del Estudiante en eLearning CENIPA
* Implementación de registro simplificado en web_drivers (/web/signup) con solo 4 campos esenciales (Nombre, Cédula de Identidad, Correo Electrónico y Contraseña) para eliminar la fricción de entrada. Habilitación de navegación e inscripción libre en cursos (slide.channel). Implementación del Gatekeeper en custom_quiz_elearning (slide_view, slide_quiz_submit, track_video_time) y sidebar del curso, bloqueando el inicio de lecciones y evaluaciones si el estudiante no ha completado su Ficha del Estudiante (res.partner.is_student_profile_completed). Incorporación de flujo de redirección fluida con gate=1 y return URL tras completar la ficha en /my/student/profile.


## [2026-09-29] Visualización Dinámica de Campos Faltantes en Ficha del Estudiante
* Se implementó el método get_missing_student_profile_fields en res.partner para auditar en tiempo real los 11 campos obligatorios del perfil de estudiante. Se conectó con _compute_is_student_profile_completed garantizando paridad exacta (Zero Drift). Se integró en CenipaStudentPortal pasando missing_profile_fields al contexto QWeb. Se diseñó el contenedor visual en portal_student_templates.xml y website_slides_templates.xml con pill badges e iconos informativos debajo de la notificación de ficha requerida.


## [2026-09-30] Aislamiento Territorial de Proyectos para Tutores y Regionales
* Se definieron reglas de seguridad a nivel de registro (ir.rule) en security/security.xml para slide.project y slide.project.deliverable. Los tutores y coordinadores regionales quedan confinados exclusivamente a los proyectos de sus estados asignados (tutor_state_ids, custom_state_id, secondary_state_ids) o donde estén explícitamente designados como tutor_ids. Se añadió vista de búsqueda view_slide_project_search en gestion_proyectos_views.xml con filtros por estado, curso y proyectos asignados.


## [2026-09-30] Mejora de Ergonomía y Protección en Revisión de Respuestas de Proyectos
* 1. Modificación de display_value en SlideProjectFormValue y SlideProjectFormCompositeRow de fields.Char a fields.Text para habilitar lectura completa y fluida de respuestas extensas sin truncamiento con elipsis (...) ni tooltips emergentes. 2. Protección de campos Many2one field_id en la vista de revisión de entregables (gestion_proyectos_views.xml) con options no_open, no_create, no_create_edit para evitar apertura de modales de definición de plantilla por parte del tutor. 3. Eliminación de botón de adición de líneas con create=false, delete=false y options no_create en form_value_ids y composite_row_ids. 4. Estilos text-wrap text-break y widget text en columnas de respuesta.


## [2026-10-09] Ampliación de rate limit y desbloqueo de usuarios en Nginx
* Calibración de la zona de autenticación en config/nginx/nginx.conf elevando la tasa sostenida de 20r/m a 300r/m (5 req/s) y la ráfaga de 10 a 100 nodelay en /web/(login|signup|reset_password) y /web/session/authenticate. Se ajusta tests/test_security_http.py a 115 peticiones POST y se actualiza documentación técnica en README.md y context/troubleshooting_nginx_solicitud_no_disponible.md para prevenir bloqueos de usuarios compartiendo redes NAT/institucionales.

## [2026-10-12] Estandarización de Presupuestos en USD ($) y Cómputo de Tasa Oficial BCV
* **Modelo de Tasas (`cenipa.exchange.rate`):** Se creó un modelo desacoplado y ligero para almacenar el histórico de tasas oficiales de cambio (Bs. / USD) con campos `date`, `rate`, `source` y `active`, indexado por fecha con método helper `get_rate_for_date()`. Se habilitó interfaz administrativa en `custom_quiz_elearning/views/cenipa_exchange_rate_views.xml` con menú dedicado en Gestión de Participantes.
* **Modelo de Proyectos (`slide.project`):** Se fijó la moneda base por defecto en USD (`base.USD`). Se agregaron campos `exchange_rate` (tasa aplicada), `ves_currency_id` (moneda Bs. `base.VES`) y `total_amount_ves` (monto total computado automáticamente en Bolívares).
* **Controlador (`ProjectFormController`):** Se integró `exchange_rate` en `NATIVE_FIELDS`, exponiendo en `get_form_schema` y `get_native_data` la tasa vigente (`current_bcv_rate`), la tasa aplicada y el contravalor en Bolívares.
* **Componentes Web OWL (`dynamic_project_form.js`):** Se adaptó la captura de presupuesto básico (`NativeProjectData`) para ingresar montos explícitamente en USD con cálculo en vivo del contravalor en Bolívares. En la Fase V (`DynamicProjectForm`), el campo de total vertical (`computed_sum_table`) presenta prefijo `$` y tarjeta de contravalor en Bolívares según la tasa vigente.
* **Reporte PDF (`slide_project_report.xml`):** Se actualizó la ficha de impresión para desglosar el presupuesto en Dólares ($ USD), la Tasa BCV aplicada y el Total en Bolívares (Bs.).
* **Pruebas Automatizadas:** Se crearon pruebas unitarias en `tests/test_project_economic.py` verificando la resolución de tasas y el cómputo de contravalor monetario.
* **Restricción de Seguridad en Tasas:** Se revocaron los permisos de escritura/creación/eliminación de tasas a `group_gestion_participantes_admin` y `group_website_slides_manager`, reservando la visibilidad del menú y la administración de tasas exclusivamente a Administradores del Sistema (`base.group_system`). El campo `exchange_rate` en la ficha de proyectos se fijó como solo lectura (`readonly="1"`).
* **Corrección de Error QWeb OWL (scope.parseFloat):** Se eliminó la invocación directa de funciones globales (`parseFloat`) dentro de las expresiones de plantilla en `NativeProjectData` y `DynamicProjectForm`. Se encapsuló la lógica en métodos de clase (`hasValidAmount`, `getFormattedRate`, `hasValidTableSum`, `formatVesTableSum`), resolviendo la excepción `TypeError: scope.parseFloat is not a function`.
* **Corrección de Variable Shadowing en Controlador (fields.Date):** Se importó `fields` desde `odoo` en `project_form_controller.py` y se renombró la variable local `fields` en `get_form_schema` a `phase_fields`, eliminando el solapamiento que causaba `AttributeError: 'slide.project.form.field' object has no attribute 'Date'` y `NameError: name 'fields' is not defined` al resolver la tasa oficial del día con `fields.Date.context_today(project)`.

## [2026-10-12] Rediseño Institucional del Formato Imprimible de Proyectos (Plantilla Proyecto Algas)
* **Incorporación de Cintillo Oficial MPPESCA / CENIPA:** Se extrajo el cintillo institucional oficial del documento de referencia y se integró como asset en `custom_quiz_elearning/static/src/img/cintillo_mppesca_cenipa.png`. Se implementó el método `get_cintillo_base64` en el modelo `slide.project` para garantizar la resolución offline libre de errores de red (`ProtocolUnknownError`) en `wkhtmltopdf`.
* **Rediseño de Portada y Ficha de Proyecto:** Portada con tipografía moderna, títulos estructurados, alineación regional y salto formal. La Ficha de Proyecto incorpora tablas de datos de coordinación/equipo y tablas consolidadas de datos económicos en USD ($), tasa oficial BCV, contravalor en Bolívares (Bs.), localización geográfica y alineación estratégica con el Plan de la Patria (7T).
* **Barras de Fase Estilizadas (Estilo Banner):** Cada una de las 5 fases del proyecto ahora se presenta con una barra banner verde claro (`#E2F0D9`) con tipografía bold y badge lateral en bloque azul marino (`#1B4965`) indicando el estado de evaluación (`APROBADO`, `ENTREGADO`, `REQUIERE MODIFICACIÓN`, `SIN EMPEZAR`).
* **Estilos Semánticos en Tablas Compuestas:** 
  - Matriz FODA con encabezado azul marino `#1B4965` y celdas de *Tipo* coloreadas semánticamente (Fortaleza en verde pastel, Oportunidad en azul pastel, Debilidad en ocre/naranja y Amenaza en rojo carmín).
  - Tablas de Actividades, Acciones y Presupuesto con encabezados verde oliva institucional (`#5C8032` / `#709255`), bordes limpios y resaltado de códigos identificadores (`OE-1`, `ACT01`).
* **Resumen Financiero y Bibliografía:** Se añadió tarjeta de resumen financiero consolidado al cierre de la Fase V con totales en USD ($) y Bolívares (Bs.), y bloque formal de Bibliografía y Referencias Técnicas avalado por CENIPA y MPPESCA.
* **Validación en Vivo:** Compilación validada en contenedor sobre el proyecto real de macroalgas (ID 171) y proyectos de alto volumen (ID 222), verificando renderizado de 9 páginas completas sin inconsistencias visuales ni errores de ejecución.

## [2026-10-14] Resiliencia contra Concurrencia en Quizzes y Videos (Prevención de "Error de Conexión")
* **Resolución de Fallos por Concurrencia en Evaluaciones (`slide.quiz.grade`):** Se blindó la inserción y actualización de calificaciones finales en `addons/custom_quiz_elearning/controllers/main.py` mediante puntos de guardado (`request.env.cr.savepoint()`). Ante condiciones de carrera por envíos rápidos o simultáneos, se captura la excepción de restricción única (`slide_quiz_grade_unique_grade_per_student`) y se conmuta a actualización atómica sin abortar la transacción de PostgreSQL ni emitir errores HTTP 500 al cliente.
* **Prevención de Transacciones Abortadas en Videos (`slide.video.interaction` y `slide.slide.partner`):** Se aislaron las operaciones de tracking de video y marcado de contenido completado dentro de bloques de savepoint independientes, evitando que excepciones de concurrencia (`could not serialize access due to concurrent update`) invaliden el bloque transaccional del cursor (`current transaction is aborted`).
* **Protección Frontend contra Clics Simultáneos:** Se implementó debouncing en `addons/custom_quiz_elearning/static/src/js/quiz_reload.js` sobre el botón `.o_wslides_js_lesson_quiz_submit`, bloqueando reenvíos dobles del formulario de evaluación mientras la primera petición está en tránsito.
* **Corrección de "Error de Conexión" en Formulario de Proyecto (`dynamic_project_form.js` y `project_form_controller.py`):**
  - Se restauró la asignación `this.state.schema = result.schema || []` en `loadSchema()`, que se había omitido inadvertidamente, provocando formularios vacíos y fallas en la carga de fases.
  - Se autorizaron los campos computados devueltos por el servidor (`total_amount_ves` y `current_bcv_rate`) en `submit_native_data()`, evitando que la validación estricta de campos (`set(data) - allowed_keys`) lance `ValidationError('El formulario contiene campos no permitidos.')` al guardar la Información Básica Universal.
  - Se agregó soporte para `exchange_rate` en `native_field_names` de `submit_form_data()`.
  - Se desenmascararon los errores de servidor en el frontend (`error?.data?.message || ...`) en lugar de fijar la cadena genérica "Error de conexión", permitiendo retroalimentación real al usuario.

## [2026-10-15] Árbol Jerárquico | Módulo custom_quiz_elearning
* Se generó autónomamente el árbol de conocimiento Módulo -> Modelos -> Campos/Métodos para `custom_quiz_elearning`.

## [2026-10-15] Árbol Jerárquico | Módulo web_drivers
* Se generó autónomamente el árbol de conocimiento Módulo -> Modelos -> Campos/Métodos para `web_drivers`.

## [2026-10-15] Corrección de Proyectos en Blanco, Concurrencia y Búsqueda de Usuario
* Restauración de this.state.schema en dynamic_project_form.js, guardias anti-concurrencia y phase_id explícito; search=_search_user_id en res.partner; reintentos transaccionales ante SerializationFailure en controllers de proyectos y portal de estudiantes.

## [2026-10-20] Árbol Jerárquico | Módulo custom_quiz_elearning
* Se generó autónomamente el árbol de conocimiento Módulo -> Modelos -> Campos/Métodos para `custom_quiz_elearning`.


## [2026-10-20] Corrección de acceso, visualización y descarga de reporte oficial PDF de proyectos
* Implementación de endpoint seguro ProjectFormController.download_project_report_pdf (/project/report/pdf/<id>) con elevación sudo(), verificación centralizada de acceso por rol/miembro y cabeceras Content-Disposition inline/attachment con nombre formal del proyecto. Actualización de botón OWL en dynamic_project_form.js y desacoplamiento de request.env a doc.env en slide_project_report.xml para garantizar resiliencia total.

## [2026-10-26] Árbol Jerárquico | Módulo custom_quiz_elearning
* Se generó autónomamente el árbol de conocimiento Módulo -> Modelos -> Campos/Métodos para `custom_quiz_elearning`.


## [2026-10-26] Modal de Rechazo y Catálogo de Motivos en Documentos Estudiantiles (cenipa.student.document)
* Implementación de cenipa.student.document.rejection.reason (catálogo con datos semilla y menú de configuración), wizard modal cenipa.student.document.reject.wizard desplegado al pulsar Rechazar Documento, visibilidad permanente de campos de rechazo en formulario de cenipa.student.document y botones rápidos en vistas de lista.

## [2026-11-05] Árbol Jerárquico | Módulo custom_quiz_elearning
* Se generó autónomamente el árbol de conocimiento Módulo -> Modelos -> Campos/Métodos para `custom_quiz_elearning`.


## [2026-11-05] eLearning & Controladores Web | Habilitación permanente de links de YouTube repetidos en un mismo curso
* Especificación SDD formalizada en implementation_plan.md para eliminar el bloqueo de URLs duplicadas en cursos eLearning.
* Sobreescritura de POST /slides/prepare_preview en WebsiteSlidesCustom (addons/custom_quiz_elearning/controllers/main.py) omitiendo la validación bloqueante por (channel_id, document_id) en Odoo 15.0 y suprimiendo el aviso 'info' en Odoo 18.0, conservando validación de URL y metadatos.
* Creación y ejecución exitosa de pruebas automatizadas en tests/test_slide_prepare_preview.py y addons/custom_quiz_elearning/tests/test_slide_duplicate_youtube.py.
* Regeneración del árbol AST de custom_quiz_elearning y actualización de context/diataxis/explanation_native_slide_duplication_restrictions.md.


## [2026-11-05] Infraestructura & Nginx | Retiro de página de error genérica error.html y rate limiting
* Desactivación de proxy_intercept_errors en config/nginx/snippets/proxy.conf y retiro de error_page en snippets/security.conf para evitar que Nginx enmascare respuestas y errores de Odoo con la pantalla genérica 'No se pudo completar la solicitud'.
* Eliminación de limit_req en /web/login, /web/signup y /web/session/authenticate en config/nginx/nginx.conf para eliminar bloqueos de reintentos concurrentes.
* Actualización documental en context/troubleshooting_nginx_solicitud_no_disponible.md.

## [2026-11-09] Árbol Jerárquico | Módulo elearning_grade_acta
* Se generó autónomamente el árbol de conocimiento Módulo -> Modelos -> Campos/Métodos para `elearning_grade_acta`.


## [2026-11-09] eLearning & Actas | Módulo Oficial de Actas de Calificaciones UBV / CENIPA (elearning_grade_acta)
* Sistematización y registro formal del nuevo módulo addons/elearning_grade_acta para Odoo 15.
* Implementación de slide.grade.acta y slide.grade.acta.line para emisión de actas oficiales vinculadas a slide.channel y slide.slide.
* Carga automatizada de participantes inscritos con notas de quizzes y evaluaciones (slide.quiz.grade).
* Conversión algorítmica de calificaciones numéricas (0-20) a palabras en español oficial ('DIECIOCHO', 'VEINTE').
* Cálculo automático de métricas de rendimiento (aprobados, reprobados, inasistencias y retirados).
* Exportación oficial en formato Excel institucional UBV (.xls) con estilos y encabezados completos mediante xlwt.
* Generación del árbol de conocimiento Diátaxis (module_elearning_grade_acta.md, model_slide_grade_acta.md, model_slide_grade_acta_line.md) y actualización de context/index.md.


## [2026-11-09] eLearning & Actas | Corrección de Herencia mail.thread y Desenmascaramiento para Administradores
* Corrección crítica para permitir la instalación de elearning_grade_acta:
* Eliminación de la condición dinámica en _inherit de SlideGradeActa que impedía heredar mail.thread y causaba el fallo de validación de los campos de chatter (message_follower_ids, activity_ids, message_ids) en grade_acta_views.xml.
* Adición explícita de la dependencia 'mail' en el __manifest__.py de elearning_grade_acta.
* Retiro de asignación forzada de usuarios en group_grade_acta_manager (security.xml) y calificación de IDs de grupos en menu_views.xml.
* Modificación en addons/web_drivers/models/security.py para omitir la sanitización genérica ('No se pudo completar la solicitud') para administradores y modo depuración, permitiendo ver las trazas reales de error.


## [2026-11-09] eLearning & Actas | Corrección de Stat Buttons en grade_acta_views.xml
* Corrección del error ParseError al instalar elearning_grade_acta:
* Se agregaron atributos name ('action_view_students', 'action_view_approved', 'action_view_failed') y type='object' a los 3 botones de estadísticas en el button_box de la vista formulario de slide.grade.acta.
* Se implementaron los métodos action_view_students, action_view_approved y action_view_failed en SlideGradeActa para abrir la lista filtrada de líneas de estudiantes al pulsar sobre las estadísticas.
* Regeneración de la ficha Diátaxis de slide.grade.acta con las nuevas firmas de métodos.

## [2026-11-10] Árbol Jerárquico | Módulo custom_quiz_elearning
* Se generó autónomamente el árbol de conocimiento Módulo -> Modelos -> Campos/Métodos para `custom_quiz_elearning`.


## [2026-11-10] Sincronización Automática de Tasas BCV y Reparación de Totales en Tablas de Proyectos
* - Implementado método 'action_fetch_bcv_rate' en 'cenipa.exchange.rate' con consulta multicanal resiliente (DolarAPI Oficial, DolarAPI Lista y BCV portal).
* - Añadido botón interactivo 'Sincronizar con API BCV' en la vista formulario 'cenipa_exchange_rate_views.xml' y configurado cron desatendido 'ir_cron_sync_bcv_exchange_rate' cada 6 horas en 'cenipa_exchange_rate_data.xml'.
* - En 'project_form_controller.py': incorporada la carga de celdas 'computed_sum_horizontal' y 'computed_multiply' en 'get_form_schema' garantizando persistencia bidireccional entre backend y cliente OWL.
* - En 'dynamic_project_form.js': incorporado 'step=any' en inputs numéricos, handler reactivo 'onCompositeCellInput' para recálculo instantáneo al teclear, acceso seguro a celdas por ID numérico o string, y reparación visual de footers y columnas que muestran 'Total'.
* - Incorporada suite de pruebas en 'test_project_economic.py' verificando la sincronización de tasas y propagación a proyectos.


## [2026-11-10] Corrección de TypeError scope.String en Componente OWL DynamicProjectForm
* - Causa raíz: En plantillas QWeb compiladas por OWL en Odoo, 'String()' no es una función global del scope del template, arrojando 'TypeError: scope.String is not a function' al evaluar inputs en tablas dinámicas.
* - Implementado helper 'getCellValue(row, colId)' en la clase 'DynamicProjectForm' resolviendo de forma segura el valor de la celda tanto para identificadores numéricos como de texto.
* - Sustituida la expresión inline en el template QWeb por 't-att-value="getCellValue(row, col.id)"'.
* - Encapsulado método 'String(val)' en las clases OWL 'DynamicProjectForm' y 'NativeProjectData' como salvaguarda preventiva.


## [2026-11-10] Recomputo Masivo de Totales y Campos Calculados de Proyectos
* - Implementado método 'action_recompute_all_totals' en 'slide.project':
* 1. Recalcula y persiste todas las celdas horizontales compuestas ('computed_sum_horizontal' y 'computed_multiply') en 'slide.project.form.composite.cell'.
* 2. Recalcula y persiste todas las sumatorias verticales de anteproyecto ('computed_sum_table') en 'slide.project.form.value'.
* 3. Reevalúa y actualiza la tasa BCV oficial ('exchange_rate') y el contravalor en Bolívares ('total_amount_ves') en todos los proyectos existentes.
* 4. Recalcula la 'Fecha de la Última Data' ('value_date') para todos los proyectos activos.
* - Integrada la ejecución automática del recomputo dentro de '_auto_init' en 'slide.project' durante la actualización del módulo.
* - Añadida Acción de Servidor '⚡ Recomputar Totales y Campos Calculados' en la vista lista/formulario de proyectos ('gestion_proyectos_views.xml').
* - Creado script standalone 'scripts/recompute_project_totals.py' ejecutable directamente vía Odoo shell.


## [2026-11-10] Plataforma Educativa | Reparación Integral de Totales en Tablas Compuestas y Recomputo de Desglose de Gastos
* - Resuelto el problema reportado en la tabla 'Desglose de Gastos por Actividad' donde la columna 'Total' y el Total del pie de tabla no reflejaban valores.
* - Normalización automática en slide_project_form.py: auto-init actualiza columnas 'Total' en Desglose de Gastos a 'computed_multiply', columnas de Cantidad/Costo a 'float', y columnas 'Total' en Distribución a 'computed_sum_horizontal'.
* - Optimización en slide_project.py: action_recompute_all_totals ahora resuelve Cantidad x Costo de forma resiliente, soporta valores en float/integer/char, persiste tanto en value_char como en value_float, y sincroniza campos de sumatoria vertical computed_sum_table y montos del proyecto.
* - Frontend OWL reactivo (dynamic_project_form.js): añadidos helpers isComputedMultiplyColumn, isComputedSumHorizontalColumn e isNumericCol. Detección automática de columnas de multiplicación y suma horizontal independientemente de discrepancias en el schema crudo.
* - Cálculo en vivo en tiempo real: al ingresar o editar valores en Cantidad y Costo Unitario, la columna Total, el pie de tabla y el total acumulado se actualizan al instante sin demoras ni necesidad de guardar previamente.
* - Validación de sintaxis exitosa en Python (py_compile) y JavaScript (node -c).


## [2026-11-10] Blindaje universal de calculo de totales en tablas compuestas y fallback para campos de sumatoria
* Se refactorizo dynamic_project_form.js para extender la deteccion heuristica de columnas de multiplicacion a cualquier tabla compuesta con columnas de cantidad y costo/precio, independientemente del nombre del campo. Se incorporo recuperacion de valores previos de total y fallback automatico en getTableVerticalSum para campos de suma vertical sin target_column_id explicito. Se ampliaron las consultas de _auto_init y action_recompute_all_totals para normalizar a computed_multiply toda columna llamada Total con costo/precio.


## [2026-11-10] Blindaje seguro de _default_exchange_rate contra UndefinedTable cenipa_exchange_rate
* Se agrego verificacion de existencia de tabla cenipa_exchange_rate en information_schema antes de invocar get_rate_for_date en _default_exchange_rate para evitar fallas durante _auto_init o migraciones iniciales.


## [2026-11-10] Creacion permanente de columna Total en Desglose de Gastos y enlace de sumatoria vertical
* Se identifico que la columna Total de tipo computed_multiply no existia en la tabla Desglose de Gastos por Actividad (field_id 28) en la base de datos de produccion, y que el campo Cantidad total del Proyecto (Monto) (field_id 27) apuntaba a la columna Monto de Actividades en vez de Gastos. Se anadio en slide.project.form.composite.column._auto_init la creacion DDL automatica de la columna Total con secuencia 60 y tipo computed_multiply para tablas de desglose/gastos, y la reasignacion automatica de target_column_id en el campo de sumatoria. En dynamic_project_form.js se incremento CACHE_BUST_ID a 1781600 y se agrego un fallback proactivo en getTableVerticalSum para detectar tablas de gastos con totales positivos si la columna principal suma 0. Se ejecuto la migracion en PostgreSQL de produccion, creandose la columna 56 y reconfigurandose el field 27 hacia la columna 56. Se ejecuto action_recompute_all_totals() en los 4 proyectos y se reinicio cenipa-web-1.


## [2026-11-10] Configuracion explicita de columnas a multiplicar en backend y reactividad instantanea en totales
* Se incorporaron los campos relacionales multiply_col1_id y multiply_col2_id en slide.project.form.composite.column para permitir al administrador configurar visualmente que dos columnas deben multiplicarse en columnas computed_multiply (Col1 x Col2). Se anadieron a la vista formulario y arbol en slide_project_form_views.xml con dominio filtrado a la misma tabla. En slide.project.form.composite.column._auto_init se automatizo la vinculacion de Cantidad y Costo Unitario para registros existentes. En project_form_controller.py se expusieron ambos IDs en el payload schema. En dynamic_project_form.js se implemento el calculo basado en los IDs seleccionados (con fallback a nombres de columnas) y se activo la reactividad inmutable en onCompositeCellInput mediante clonacion de arrays en el Proxy reactivo de OWL 1, garantizando que tanto la celda Total como el pie de tabla se refresquen de inmediato al teclear. Se actualizo y desplego en produccion.


## [2026-11-10] Despliegue integral en servidor de produccion real seminar (172.17.88.32)
* Se identifico que el entorno de produccion real activo se encuentra en 172.17.88.32 bajo el proyecto seminar (/home/cfuentes/seminar). Se ejecuto git pull en origin/main, actualizacion del modulo custom_quiz_elearning en seminar-web-1, verificacion y vinculacion automatica de multiply_col1_id (112: Cantidad) y multiply_col2_id (113: Costo Unitario) en la columna 114 (Total), reasignacion de target_column_id=114 en el campo 55 (Cantidad total del Proyecto (Monto)). Se recomputaron masivamente los 119 proyectos reales de los estudiantes del diplomado y se reinicio el contenedor seminar-web-1.


## [2026-11-10] Reparación de visualización de totales en DOM, serialización de sumatoria y purga de bundles de assets
* Se identificó que el navegador del usuario retenía en caché de disco el bundle web.assets_frontend_lazy viejo y que el controlador no serializaba el valor precargado de campos computed_sum_table (campo 55 quedaba en blanco). Se actualizaron en project_form_controller.py los bloques de existing_values y defaults para incluir computed_sum_table (retornando 6504.0 para el proyecto 98). En dynamic_project_form.js se cambiaron las celdas de las columnas computed_multiply y computed_sum_horizontal de inputs deshabilitados a divs con nodos de texto directo (<t t-esc='...'/>), garantizando visibilidad inmediata con estilo verde negrita y fallback a los valores guardados en base de datos. Se robusteció getTableVerticalSum, formatVesTableSum y getColumnVerticalTotal para incorporar fallbacks a valores precargados. Se eliminaron en PostgreSQL de producción 172.17.88.32 todos los attachments de assets_frontend, forzando la regeneración de un bundle nuevo (ID 7333 con hash 6e2093f) conteniendo la versión CENIPA_DYNAMIC_FORM_VERSION = '20261111_024000'. Se reiniciaron los contenedores seminar-web-1 y seminar-nginx-1.


## [2026-11-10] Restauración de attachments SCSS personalizados y compilación exitosa de assets_frontend
* Al purgar los bundles generados automáticamente se había eliminado el registro ir_attachment id 709 correspondiente al SCSS personalizado del tema web (/website/static/src/scss/user_custom_rules.custom.web.assets_frontend.scss). Se restauraron de inmediato las entradas 709 (user_custom_rules.scss) y 738 (user_custom_javascript.js) desde el respaldo físico conservando su store_fname exacto en el filestore. Se forzó la compilación controlada de los bundles web.assets_frontend y web.assets_frontend_lazy, confirmándose que la compilación de estilos SCSS y scripts JS finalizó con éxito generando los bundles 7336, 7337, 7338 y 7339 respondiendo HTTP 200.


## [2026-11-10] Despliegue y resolucion definitiva de renderizado de totales y computados en produccion
* Se extrajeron todas las operaciones matematicas y logica de columnas computadas (parseNumber, getCellValue, isComputedMultiplyColumn, isComputedSumHorizontalColumn, isNumericCol, calculateRowMultiply, calculateRowSum, calculateTableVerticalSum, calculateColumnVerticalTotal) como funciones puras de modulo en dynamic_project_form.js, eliminando de raiz el TypeError de OWL 1 al evaluar expresiones en el scope del template QWeb sin this ligado. Se eliminaron sintaxis incompatibles con node antiguos (optional chaining), se incrementaron las versiones y se desplego en el servidor de produccion 172.17.88.32 (seminar), actualizando custom_quiz_elearning, purgando los bundles de assets de forma segura sin afectar los adjuntos 709 y 738, y verificando HTTP 200 en produccion.


## [2026-11-11] Migracion arquitectonica a estado reactivo puro en OWL 1 (Odoo 15)
* Se identifico que el compilador de plantillas QWeb de OWL 1 en Odoo 15 no esta disenado para evaluar funciones de instancia complejas en expresiones t-esc o t-att-value. Se migro toda la logica de calculo al estado reactivo puro (useState) mediante el metodo recomputeAllFormTotals, el cual mantiene sincronizados row.cells[col.id], state.columnTotals[field.id] y state.values[field.id]. Las expresiones de plantilla ahora leen exclusivamente del estado inmutable reactivo, erradicando cualquier fallo en el ciclo de vida del DOM. Desplegado y verificado bundle 7355 (v20261111_063000) en produccion 172.17.88.32.


## [2026-11-11] Eliminación de llamadas a funciones y constructores globales en plantillas OWL 1 de Odoo 15
* Se diagnosticó la causa raíz por la cual los campos computados y totales de fila y pie de tabla no renderizaban en Odoo 15: el analizador léxico de OWL 1 (RESERVED_WORDS en owl.js) no incluye constructores globales de JavaScript como String o parseFloat, reescribiéndolos como llamadas al contexto (context.String / context.parseFloat). Al no estar definidos en la instancia, lanzaban TypeErrors silenciosos que abortaban el renderizado del virtual DOM. Se refactorizó dynamic_project_form.js para calcular y preformatear de forma 100% reactiva en el estado: sumTableFormatted, sumTableVes, sumTableHasValue, formattedBcvRate, columnTotals y marcas booleanas estáticas (col.is_computed, col.is_numeric, field.has_numeric_columns). Las plantillas QWeb ahora leen exclusivamente propiedades del estado sin llamadas a funciones ni expresiones complejas. Se desplegó en producción 172.17.88.32, se purgaron bundles en DB preservando adjuntos personalizados (709, 738), se verificó la compilación limpia del bundle 7360 (v20261111_085500) y se validó el cálculo de 6504.00 y 5.864.120,22 Bs.


## [2026-11-11] Verificación de DOM en vivo y limpieza de logs de renderizado
* Se verificó mediante Chromium headless contra la sesión real del estudiante en producción que el DOM renderiza de forma óptima: field_55 con value='6504.00', Contravalor estimado en 'Bs. 5.848.855,33' y footers de tabla con '921.00', '1556.50' y '6504.00'. Se silenciaron los logs repetitivos de getCorrelativeOptions que saturaban la consola del navegador y se desplegó el bundle 7363 (v20261111_091000).


## [2026-11-11] Corrección de regla CSS destructiva en quiz_styles.css que ocultaba totales
* Se descubrió que en addons/custom_quiz_elearning/static/src/css/quiz_styles.css existía una regla global '.text-success.font-weight-bold { display: none !important; }' diseñada originalmente para ocultar los puntos XP de los cuestionarios eLearning. Dicha regla colisionaba con los elementos calculados del formulario (.text-success.font-weight-bold), provocando que los nodos HTML existieran en el DOM pero fueran completamente invisibles al usuario. Se acotó la regla a '.o_wslides_js_lesson_quiz_validation .text-success.font-weight-bold', se crearon clases CSS dedicadas con alta especificidad (.cenipa-total-cell, .cenipa-total-badge, .cenipa-ves-amount) en dynamic_form.css y se actualizaron los templates de dynamic_project_form.js. Desplegado en producción con bundle JS 7366 y CSS 7367.


## [2026-11-11] Corrección de AccessError en slide.project y Reporte PDF QWeb para usuarios Portal
* Se identificó y resolvió el error odoo.exceptions.AccessError sobre el modelo slide.project ocurrido durante la descarga del reporte PDF oficial (custom_quiz_elearning.report_slide_project / template 2482) por parte de usuarios estudiantes (grupo base.group_portal, ej. usuario ID 2274). En ir.model.access.csv se añadieron los permisos de lectura para base.group_portal en slide.project, slide.project.phase, slide.project.deliverable, cenipa.plan.* y los modelos del form builder. En security.xml se establecieron las reglas de registro rule_slide_project_portal y rule_slide_project_deliverable_portal acotadas a los participantes y líderes del proyecto. En models/slide_project.py se implementó el AbstractModel ReportSlideProject (report.custom_quiz_elearning.report_slide_project) con _get_report_values elevando con sudo() la consulta de los registros para el motor QWeb. Se actualizó el módulo custom_quiz_elearning en producción (172.17.88.32) y se validó en Python shell el renderizado exitoso de 127.690 bytes de PDF.


## [2026-12-14] Integración de Gestión Escolar (`elearning_cenipa_school`) y mejoras XLSX en `elearning_grade_acta`
* Se integraron los commits de `daniel-lopez07` desde `elearning_cenipa`:
  1. `elearning_grade_acta`: migración de exportación `.xls` (`xlwt`) a `.xlsx` (`xlsxwriter` + `PIL`) con logo institucional dinámico (`header_logo`) y cintillo inferior, redondeo entero `ROUND_HALF_UP`, deduplicación por C.I. y omisión de inasistencias en cero.
  2. `elearning_cenipa_school`: nuevo módulo de gestión escolar (`cenipa.school` enlazado a `res.partner` `type='school'`, `cenipa.school.grade`, `cenipa.school.student`, `cenipa.school.thematic.line`, `cenipa.school.visit`, wizards de registro/confirmación y reglas de seguridad multi-estado para facilitadores).
* Correcciones posteriores a la auditoría:
  - En `addons/elearning_cenipa_school/models/school_grade.py`, se elevó `.sudo()` al limpiar visitas pendientes en `_sync_visits_from_thematic_line()` (previa validación de ausencia de visitas confirmadas) para evitar `AccessError` cuando un facilitador cambia la línea temática, y se agregó el test `test_04_facilitator_can_change_thematic_line_with_pending_visits`.
  - En `addons/elearning_grade_acta/models/grade_acta_line.py`, se extrajo `_format_grade_words()` para que `write()` omita `'CERO'` en líneas con estado `attendance_loss` o `withdrawn`, manteniendo paridad con `create()` y `action_export_xls()`.
