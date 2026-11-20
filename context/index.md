# Contexto del Proyecto — CENIPA Campus Universitario (Odoo 18)

## Visión General
Arquitectura modular de Campus Universitario (SIS + LMS) sobre **Odoo 18**, separando la gestión académica institucional (Programas, Pensum, Períodos, Secciones, Inscripción, Kardex y Egreso) del entorno virtual de aprendizaje (`website_slides`).

## Mapa de Documentación
* [Reglas de Negocio Académicas](business_rules.md) — Escalas, UC, prelaciones, períodos, matrícula y egreso.
* [Reglas de Ingeniería y Calidad](engineering_rules.md) — Capas, límites de tamaño, seguridad, Odoo 18 estricto y guardrails automáticos.
* [Arquitectura y Roadmap por Fases](architecture.md) — Diagramas ER, capas (`models/` vs `services/` vs `controllers/`) y estado de implementación.
* [Variables de Entorno de Ejemplo](../.env.example) — Referencia de configuración de contenedores.
* [Registro de Cambios](log.md) — Historial técnico de la rama `v18/develop`.

## Estado Actual de Módulos (`addons/`)
| Módulo | Fase | Estado | Responsabilidad |
| :--- | :---: | :---: | :--- |
| `cenipa_academic_core` | Fase 1 | ✅ Implementado | Sedes, Facultades, Modalidades, Niveles, Escalas, Programas, Pensum versionado, Materias, Prelaciones y Equivalencias |
| `cenipa_academic_offer` | Fase 2 | ⏳ Planificado | Años lectivos, Períodos, Ventanas, Cohortes, Secciones, Cupos, Horarios y puente LMS |
| `cenipa_admission` | Fase 3 | ⏳ Planificado | Admisión, Matrícula, Estados estudiantiles y Recaudos por programa |
| `cenipa_enrollment` | Fase 4 | ⏳ Planificado | Carrito de inscripción, motor de prelaciones/choques/UC, adición/retiro |
| `cenipa_grading` | Fase 5 | ⏳ Planificado | Asistencia, PI, Plan ponderado, Gradebook y Reparaciones |
| `cenipa_control_estudios` | Fase 6 | ⏳ Planificado | Actas UBV integradas, Rectificación auditada, Kardex e Índice |
| `cenipa_graduation` | Fase 7 | ⏳ Planificado | Auditoría de grado, Constancias, Certificados y Verificación QR |

