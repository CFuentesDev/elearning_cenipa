---
title: "Modelo ORM: slide.grade.acta.line"
type: reference
date: 2026-11-09
tags: [reference, odoo, model, elearning_grade_acta]
status: active
---

# 🗄️ Modelo ORM: `slide.grade.acta.line`

> **Ubicación:** [← Volver al Módulo elearning_grade_acta](../modules/module_elearning_grade_acta.md) | **Clase Python:** `SlideGradeActaLine`

## 📌 Descripción
Línea de Acta de Calificaciones

---

## 📐 Tabla de Campos
| Campo | Tipo | Requerido | Etiqueta |
|---|---|---|---|
| `acta_id` | `Many2one` | **Sí** | Acta de Calificaciones |
| `sequence` | `Integer` | No | Nº |
| `partner_id` | `Many2one` | No | Participante |
| `ci` | `Char` | No | C.I. |
| `last_name` | `Char` | **Sí** | Apellidos |
| `first_name` | `Char` | **Sí** | Nombres |
| `grade_num` | `Float` | No | Nota Definitiva (en números) |
| `grade_words` | `Char` | No | Nota Definitiva (en letras) |
| `status` | `Selection` | **Sí** | Condición |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|
| `_onchange_grade_num()` | `@api.onchange` | `self` |
| `_onchange_partner_id()` | `@api.onchange` | `self` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo elearning_grade_acta](../modules/module_elearning_grade_acta.md)
- [Modelo `slide.grade.acta`](model_slide_grade_acta.md)
- [Módulo `custom_quiz_elearning`](../modules/module_custom_quiz_elearning.md)
- [Modelo `slide.quiz.grade`](model_slide_quiz_grade.md)
