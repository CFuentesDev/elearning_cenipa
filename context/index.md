# CENIPA Knowledge Base & Context Wiki

## Visión General
Documentación técnica centralizada del sistema Odoo CENIPA (E-learning, Proyectos, Evaluaciones y Certificación Automática).

## Módulos del Sistema
- [Custom Quiz E-Learning](file:///home/cfuentesdev/Documents/cenipa/addons/custom_quiz_elearning)
- [Auto Certification](file:///home/cfuentesdev/Documents/cenipa/addons/auto_certification)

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

## Diagramas y Arquitectura
- **[Plan de Integración CENIPA · Sistema SIRENA](diagrams/cenipa-sirena-integration.html):** Visualización interactiva y flujo de integración entre Odoo CENIPA y el sistema SIRENA.

## Registro de Cambios
- Ver [log.md](file:///home/cfuentesdev/Documents/cenipa/context/log.md)

* [Módulo Odoo: custom_quiz_elearning](diataxis/modules/module_custom_quiz_elearning.md): Árbol jerárquico de modelos y controladores.

* [Módulo Odoo: custom_certificate](diataxis/modules/module_custom_certificate.md): Árbol jerárquico de modelos y controladores.

* [Módulo Odoo: auto_certification](diataxis/modules/module_auto_certification.md): Árbol jerárquico de modelos y controladores.
