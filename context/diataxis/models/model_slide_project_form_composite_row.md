---
title: "Modelo ORM: slide.project.form.composite.row"
type: reference
date: 2026-10-20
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
| `display_value` | `Text` | No | Resumen de Fila |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|
| `_compute_display_value()` | `@api.depends` | `self` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Gestión de Cuotas de Compromiso y Desembolso](../../sigecof_cuotas_compromiso_desembolso.md)
- [Sistema Integrado SIGESP y Matriz de Integración](../../sigesp_manual_general_integracion.md)
