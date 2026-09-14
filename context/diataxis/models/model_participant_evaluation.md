---
title: "Modelo ORM: participant.evaluation"
type: reference
date: 2026-09-14
tags: [reference, odoo, model, custom_quiz_elearning]
status: active
---

# 🗄️ Modelo ORM: `participant.evaluation`

> **Ubicación:** [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md) | **Clase Python:** `ParticipantEvaluation`

## 📌 Descripción
Ficha Evaluativa del Participante

---

## 📐 Tabla de Campos
| Campo | Tipo | Requerido | Etiqueta |
|---|---|---|---|
| `tutor_id` | `Many2one` | **Sí** | Tutor |
| `tutor_course_ids` | `Many2many` | No |  |
| `tutor_participant_ids` | `Many2many` | No |  |
| `course_id` | `Many2one` | **Sí** | Curso |
| `student_id` | `Many2one` | **Sí** | Estudiante |
| `display_name` | `Char` | No | Referencia |
| `fortalezas` | `Html` | No | Fortalezas |
| `debilidades` | `Html` | No | Debilidades |
| `nivel_participacion` | `Selection` | No | Nivel de Participación |
| `ritmo_aprendizaje` | `Selection` | No | Ritmo de Aprendizaje |
| `autonomia` | `Selection` | No | Autonomía |
| `responsabilidad` | `Selection` | No | Responsabilidad y Puntualidad |
| `compromiso` | `Selection` | No | Compromiso |
| `calidad_conexion` | `Selection` | No | Calidad de Conexión/Acceso |
| `disponibilidad_equipo` | `Selection` | No | Disponibilidad de Equipo |
| `riesgo_desercion` | `Selection` | No | Riesgo de Deserción |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|
| `_compute_display_name()` | `@api.depends` | `self` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Especificación Técnica: Plantilla Oficial y Formato Base de Proyectos](../../project_template_specification.md)
- [Solución a Columna Inexistente tras git pull en Odoo](../../odoo_module_upgrade_troubleshooting.md)
- [Índice General de Documentación](../../index.md)
