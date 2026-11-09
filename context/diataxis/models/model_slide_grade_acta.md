---
title: "Modelo ORM: slide.grade.acta"
type: reference
date: 2026-11-09
tags: [reference, odoo, model, elearning_grade_acta]
status: active
---

# 🗄️ Modelo ORM: `slide.grade.acta`

> **Ubicación:** [← Volver al Módulo elearning_grade_acta](../modules/module_elearning_grade_acta.md) | **Clase Python:** `SlideGradeActa`

## 📌 Descripción
Acta Oficial de Calificaciones eLearning

---

## 📐 Tabla de Campos
| Campo | Tipo | Requerido | Etiqueta |
|---|---|---|---|
| `name` | `Char` | **Sí** | Número de Acta |
| `state` | `Selection` | No | Estado |
| `channel_id` | `Many2one` | **Sí** | Curso / Diplomado |
| `slide_id` | `Many2one` | **Sí** | Clase / Unidad Curricular |
| `date` | `Date` | **Sí** | Fecha del Acta |
| `institution` | `Char` | **Sí** | Institución |
| `general_direction` | `Char` | **Sí** | Dirección General |
| `national_coordination` | `Char` | **Sí** | Coordinación Nacional |
| `regional_coordination` | `Char` | **Sí** | Coordinación Regional |
| `program_name` | `Char` | **Sí** | Programa / Diplomado |
| `teacher_id` | `Many2one` | No | Profesor (a) de la U.C. |
| `teacher_name` | `Char` | No | Nombre del Profesor (a) |
| `teacher_vat` | `Char` | No | C.I. del Profesor |
| `term` | `Char` | No | Tramo |
| `hours` | `Float` | No | Nº de Horas |
| `cohort` | `Char` | No | Cohorte |
| `venue` | `Char` | No | Sede |
| `uc_type` | `Selection` | No | Tipo de Unidad Curricular |
| `credits` | `Float` | No | Unidades Crédito |
| `min_passing_grade` | `Float` | No | Nota Mínima Aprobatoria |
| `coordinator_name` | `Char` | No | Cargo Coordinación |
| `coordinator_eje` | `Char` | No | Eje Geopolítico |
| `coordinator_person` | `Char` | No | Nombre del Coordinador (a) |
| `coordinator_vat` | `Char` | No | C.I. Coordinador (a) |
| `legal_note` | `Text` | No | Nota Legal |
| `line_ids` | `One2many` | No | Estudiantes y Calificaciones |
| `count_total` | `Integer` | No | Total Estudiantes |
| `count_approved` | `Integer` | No | Nº Estudiantes Aprobados |
| `count_failed` | `Integer` | No | Nº Estudiantes Reprobados |
| `count_attendance_loss` | `Integer` | No | Nº U.C. Perdidas por Inasistencias |
| `count_withdrawn` | `Integer` | No | Nº Estudiantes Retirados |
| `export_file` | `Binary` | No | Archivo Excel Generado |
| `export_filename` | `Char` | No | Nombre del Archivo |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|
| `create()` | `@api.model` | `self`, `vals` |
| `_compute_statistics()` | `@api.depends` | `self` |
| `_onchange_channel_id()` | `@api.onchange` | `self` |
| `_onchange_slide_id()` | `@api.onchange` | `self` |
| `_onchange_teacher_id()` | `@api.onchange` | `self` |
| `action_confirm()` | N/A | `self` |
| `action_done()` | N/A | `self` |
| `action_draft()` | N/A | `self` |
| `action_cancel()` | N/A | `self` |
| `action_view_students()` | N/A | `self` |
| `action_view_approved()` | N/A | `self` |
| `action_view_failed()` | N/A | `self` |
| `_convert_grade_to_words()` | `@api.model` | `self`, `grade_num` |
| `_extract_partner_name_ci()` | `@api.model` | `self`, `partner` |
| `action_load_students()` | N/A | `self` |
| `action_export_xls()` | N/A | `self` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo elearning_grade_acta](../modules/module_elearning_grade_acta.md)
- [Gestión de Cuotas de Compromiso y Desembolso](../../sigecof_cuotas_compromiso_desembolso.md)
- [Sistema Integrado SIGESP y Matriz de Integración](../../sigesp_manual_general_integracion.md)
