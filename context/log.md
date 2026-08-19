# Context Log

Historial de cambios y actualizaciones en el Wiki / Context de CENIPA.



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
