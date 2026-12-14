## 🧭 Mapas de Contenido Estratégicos (MOCs - Puertas de Entrada)
Para facilitar la navegación semántica y optimizar el consumo de contexto, la base de conocimiento se estructura en 4 grandes pilares temáticos:
* 🐟 [MOC 1: Investigación Pesquera, Biológica y Muestreo en Campo](mocs/moc_investigacion_pesquera.md) - Especies monitoreadas, biometría y matrices.
* 📱 [MOC 2: Ecosistema Móvil app_cenipa y Arquitectura Offline-First](mocs/moc_mobile_offline.md) - Flutter, ObjectBox, ergonomía y sincronización.
* 💼 [MOC 3: Gestión Pública ERP, Migración SIGESP y Nómina ONAPRE](mocs/moc_gestion_erp_sigesp.md) - Nómina, tabuladores, presupuesto y brechas.
* 🛡️ [MOC 4: Operaciones, Soporte, Ciberseguridad e Infraestructura](mocs/moc_operaciones_infraestructura.md) - Helpdesk, chat en tiempo real, SUSCERTE y Kuma.

---


# CENIPA Knowledge Base & Context Wiki

## Visión General
Documentación técnica centralizada del sistema Odoo CENIPA (E-learning, Proyectos, Evaluaciones y Certificación Automática).

## Módulos del Sistema
- [Custom Quiz E-Learning](file:///home/cfuentesdev/Documents/cenipa/addons/custom_quiz_elearning)
- [Auto Certification](file:///home/cfuentesdev/Documents/cenipa/addons/auto_certification)
- [Gestión Escolar CENIPA (`elearning_cenipa_school`)](file:///home/cfuentesdev/Documentos/cenipa/addons/elearning_cenipa_school)

- **[Especificación Técnica: Plantilla Oficial y Formato Base de Proyectos](project_template_specification.md):**
  Detalle integral de la estructura base (`slide.project`), las 5 fases dinámicas de la Plantilla Oficial, tablas compuestas, sumatorias automáticas y flujo de entregables/evaluación.
- **[Diagnóstico de Carga: Material de Apoyo 625](troubleshooting_material_apoyo_625.md):**
  Diagnóstico de causas de bloqueo por prelación secuencial, permisos de adjuntos e instrucciones de validación y liberación.
- **[Auditoría Técnica del Sistema de Certificados](certification_system_audit.md):**
  Análisis exhaustivo del flujo de emisión, plantillas QWeb (`custom_1` y `custom_2`), hooks de auto-certificación, hallazgos críticos de diseño y plan de remediación.
- **[Diagnóstico y Corrección de Quizzes sin Calificación por Video Previo](quiz_video_fix.md):**
  Fórmula y scripts ORM / SQL para identificar y resetear participantes con `completed = True` en lecciones de video a las que se les añadió quiz posteriormente sin haber presentado la evaluación.
- **[Generación Masiva de Calificaciones y Respuestas por Promediación (SQL)](quiz_promediation_sql.md):**
  Script SQL transaccional para calcular el promedio personal de cada estudiante y generar sus calificaciones (`slide_quiz_grade`) e intentos sintéticos proporcionales (`slide_quiz_attempt`).
- **[Solución a Columna Inexistente tras git pull en Odoo](odoo_module_upgrade_troubleshooting.md):**
  Instrucciones para resolver `UndefinedColumn: column slide_channel.project_template_id does not exist` mediante la actualización del módulo `custom_quiz_elearning` en servidores de calidad/producción.
- **[Diagnóstico y Solución: TypeError NewId en Ordenamiento de Contenidos](troubleshooting_newid_sort_error.md):**
  Resolución del error `TypeError: '<' not supported between instances of 'NewId' and 'NewId'` al agregar o editar diapositivas en cursos mediante la clave segura `_slide_sort_key`.
- **[Guía Técnica: Paneles y Gráficos del Diplomado en Grafana](grafana_diplomado_dashboard_guide.md):**
  Consultas SQL optimizadas en PostgreSQL, configuración de paneles nativos (*Bar Chart*) y plugin *Apache ECharts*, y modelo JSON del dashboard (`dashboards/grafana_diplomado_jovenes.json`) para visualizar avance por fases y distribución nacional.
- **[Guía Técnica: Gráficos y Dashboard del Módulo de Proyectos en Grafana](grafana_proyectos_dashboard_guide.md):**
  Consultas SQL completas, filtros por curso/fase/estado/financiamiento, métricas KPI, avance por fases, alineación con Plan de la Patria (7T), carga de tutores, y modelo JSON exportable (`dashboards/grafana_modulo_proyectos.json`).
- **[Diagnóstico y Solución: Error Nginx 'No se pudo completar la solicitud'](troubleshooting_nginx_solicitud_no_disponible.md):**
  Diagnóstico de causas de intercepción HTTP, desbloqueo de acceso `/web`, calibración de rate limits y configuración de subredes de proxies de confianza.
- **[Análisis Arquitectónico y Técnico: Ecosistema REDINPESCA](analisis_modulo_redinpesca.md):**
  Detalle integral del módulo `cenipa_redinpesca`, modelos ORM de perfiles y currículum, caracterización productiva dinámica (EAV), validación documental, snippets geoespaciales (Leaflet + ArcGIS) y módulos puente con Actividades y SIRENA.
- **[Onboarding Rápido y Gatekeeper de Ficha del Estudiante](diataxis/explanation_quick_signup_and_student_gatekeeper.md):**
  Arquitectura de registro ágil en `/web/signup` (Nombre, Cédula, Correo, Clave), inscripción libre a cursos e intercepción de acceso a lecciones/evaluaciones hasta completar la Ficha del Estudiante en `/my/student/profile`.
- **[Restricciones Nativas y Habilitación de Links Repetidos en eLearning (`slide.slide`)](diataxis/explanation_native_slide_duplication_restrictions.md):**
  Análisis comparativo (Odoo 15.0 vs Odoo 18.0) de `_sql_constraints` en `slide.slide` y sobreescritura de `POST /slides/prepare_preview` en `WebsiteSlidesCustom` para permitir reutilizar links de YouTube en múltiples clases de un mismo curso.

## Diagramas y Arquitectura
- **[Plan de Integración CENIPA · Sistema SIRENA](diagrams/cenipa-sirena-integration.html):** Visualización interactiva y flujo de integración entre Odoo CENIPA y el sistema SIRENA.

## Registro de Cambios
- Ver [log.md](file:///home/cfuentesdev/Documents/cenipa/context/log.md)

* [Módulo Odoo: custom_quiz_elearning](diataxis/modules/module_custom_quiz_elearning.md): Árbol jerárquico de modelos y controladores.

* [Módulo Odoo: custom_certificate](diataxis/modules/module_custom_certificate.md): Árbol jerárquico de modelos y controladores.

* [Módulo Odoo: auto_certification](diataxis/modules/module_auto_certification.md): Árbol jerárquico de modelos y controladores.

* [Módulo Odoo: web_drivers](diataxis/modules/module_web_drivers.md): Árbol jerárquico de modelos y controladores.

* [Módulo Odoo: elearning_grade_acta](diataxis/modules/module_elearning_grade_acta.md): Árbol jerárquico de modelos y controladores.

* **Módulo Odoo: `elearning_cenipa_school` (`addons/elearning_cenipa_school`):** Gestión escolar CENIPA (escuelas con `res.partner` `type='school'`, grados/secciones, matrícula por género, líneas temáticas y visitas secuenciales con evidencia fotográfica).
