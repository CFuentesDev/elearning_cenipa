---
title: "Modelo ORM: slide.project"
type: reference
date: 2026-09-14
tags: [reference, odoo, model, custom_quiz_elearning]
status: active
---

# 🗄️ Modelo ORM: `slide.project`

> **Ubicación:** [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md) | **Clase Python:** `SlideProject`

## 📌 Descripción
Proyecto de Curso

---

## 📐 Tabla de Campos
| Campo | Tipo | Requerido | Etiqueta |
|---|---|---|---|
| `name` | `Char` | **Sí** | Nombre del Proyecto |
| `description` | `Text` | No | Descripción detallada de la situación o realidad actual |
| `channel_id` | `Many2one` | **Sí** | Curso |
| `start_date` | `Date` | No | Fecha de inicio del proyecto |
| `funding_source` | `Selection` | No | Fuentes de Financiamiento |
| `currency_id` | `Many2one` | No | Moneda |
| `total_amount_current_year` | `Monetary` | No | Monto total |
| `coordinator_id` | `Many2one` | No | Responsable Tutor |
| `coordinator_vat` | `Char` | No | Cédula |
| `coordinator_email` | `Char` | No | Correo electrónico |
| `coordinator_phone` | `Char` | No | Teléfono |
| `transformation_id` | `Many2one` | No | Transformación |
| `historic_alignment_axis_id` | `Many2one` | No | Eje de Alineación Histórica |
| `strategic_impulse_line_id` | `Many2one` | No | Línea de Impulso Estratégica |
| `action_focus_id` | `Many2one` | No | Foco de Acción |
| `state_id` | `Many2one` | No | Estado |
| `municipality_id` | `Many2one` | No | Municipio |
| `parish_id` | `Many2one` | No | Parroquia |
| `commune_code` | `Char` | No | Código de la Comuna |
| `commune_name` | `Char` | No | Nombre de la Comuna |
| `commune_location` | `Text` | No | Dirección Exacta (ej. Calle Principal, Sector El Sol) |
| `tutor_ids` | `Many2many` | No | Tutores Asignados |
| `phase_id` | `Many2one` | No | Fase Actual |
| `form_template_id` | `Many2one` | No | Plantilla de Proyecto |
| `form_value_ids` | `One2many` | No | Respuestas del Formulario |
| `composite_row_ids` | `One2many` | No | Filas de Tablas Compuestas |
| `leader_id` | `Many2one` | No | Líder del Proyecto |
| `leader_state_id` | `Many2one` | No | Estado |
| `participant_ids` | `Many2many` | No | Participantes |
| `deliverable_ids` | `One2many` | No | Entregables |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|
| `_check_participants_unique_project()` | `@api.constrains` | `self` |
| `create()` | `@api.model` | `self`, `vals` |
| `write()` | N/A | `self`, `vals` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Especificación Técnica: Plantilla Oficial y Formato Base de Proyectos](../../project_template_specification.md)
- [Solución a Columna Inexistente tras git pull en Odoo](../../odoo_module_upgrade_troubleshooting.md)
- [Índice General de Documentación](../../index.md)
