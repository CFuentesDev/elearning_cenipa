---
title: "Modelo ORM: slide.project.form.value"
type: reference
date: 2026-11-05
tags: [reference, odoo, model, custom_quiz_elearning]
status: active
---

# 🗄️ Modelo ORM: `slide.project.form.value`

> **Ubicación:** [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md) | **Clase Python:** `SlideProjectFormValue`

## 📌 Descripción
Respuesta del Formulario

---

## 📐 Tabla de Campos
| Campo | Tipo | Requerido | Etiqueta |
|---|---|---|---|
| `project_id` | `Many2one` | **Sí** | Proyecto |
| `field_id` | `Many2one` | **Sí** | Definición de Campo |
| `value_char` | `Char` | No | Texto |
| `value_text` | `Text` | No | Texto Largo |
| `value_integer` | `Integer` | No | Entero |
| `value_float` | `Float` | No | Decimal |
| `value_date` | `Date` | No | Fecha |
| `value_boolean` | `Boolean` | No | Booleano |
| `value_selection_id` | `Many2one` | No | Selección |
| `value_reference` | `Reference` | No | Referencia Many2one |
| `is_approved` | `Boolean` | No | Aprobado |
| `tutor_comment` | `Text` | No | Comentario |
| `display_value` | `Text` | No | Respuesta |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|
| `_compute_value_date()` | `@api.depends` | `self` |
| `_inverse_value_date()` | N/A | `self` |
| `_compute_display_value()` | `@api.depends` | `self` |
| `_get_models()` | `@api.model` | `self` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Gestión de Cuotas de Compromiso y Desembolso](../../sigecof_cuotas_compromiso_desembolso.md)
- [Sistema Integrado SIGESP y Matriz de Integración](../../sigesp_manual_general_integracion.md)
