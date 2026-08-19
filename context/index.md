# CENIPA Knowledge Base & Context Wiki

## Visión General
Documentación técnica centralizada del sistema Odoo CENIPA (E-learning, Proyectos, Evaluaciones y Certificación Automática).

## Módulos del Sistema
- [Custom Quiz E-Learning](file:///home/cfuentesdev/Documents/cenipa/addons/custom_quiz_elearning)
- [Auto Certification](file:///home/cfuentesdev/Documents/cenipa/addons/auto_certification)

## Consultas de Mantenimiento y Auditoría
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
