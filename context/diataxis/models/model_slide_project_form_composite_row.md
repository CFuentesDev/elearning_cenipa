---
title: "Modelo ORM: slide.project.form.composite.row"
type: reference
date: 2026-09-07
tags: [reference, odoo, model, custom_quiz_elearning]
status: active
---

# 🗄️ Modelo ORM: `slide.project.form.composite.row`

> **Ubicación:** [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md) | **Clase Python:** `SlideProjectFormCompositeRow`

## 📌 Descripción
Fila de Tabla Compuesta

---

## 📐 Tabla de Campos
| Campo | Tipo | Requerido | Etiqueta |
|---|---|---|---|
| `project_id` | `Many2one` | **Sí** | Proyecto |
| `field_id` | `Many2one` | **Sí** | Campo Tabla |
| `cell_ids` | `One2many` | No | Celdas |
| `is_approved` | `Boolean` | No | Aprobado |
| `tutor_comment` | `Text` | No | Comentario |
| `display_value` | `Char` | No | Resumen de Fila |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|
| `_compute_display_value()` | `@api.depends` | `self` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Diagnóstico y Corrección de Quizzes sin Calificación](../../quiz_video_fix.md)
- [Generación Masiva de Calificaciones (SQL)](../../quiz_promediation_sql.md)
