---
title: "Modelo ORM: slide.project.form.field"
type: reference
date: 2026-10-20
tags: [reference, odoo, model, custom_quiz_elearning]
status: active
---

# 🗄️ Modelo ORM: `slide.project.form.field`

> **Ubicación:** [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md) | **Clase Python:** `SlideProjectFormField`

## 📌 Descripción
Campo de Formulario Dinámico

---

## 📐 Tabla de Campos
| Campo | Tipo | Requerido | Etiqueta |
|---|---|---|---|
| `template_id` | `Many2one` | **Sí** | Plantilla |
| `phase_id` | `Many2one` | No | Fase Asignada |
| `name` | `Char` | **Sí** | Etiqueta (Label) |
| `tab_name` | `Char` | No | Pestaña |
| `sequence` | `Integer` | No | Secuencia |
| `field_type` | `Selection` | **Sí** | Tipo de Campo |
| `required` | `Boolean` | No | Obligatorio |
| `single_row` | `Boolean` | No | Fila Única (Tablas) |
| `is_computed` | `Boolean` | No | Calculado Automáticamente |
| `compute_logic` | `Selection` | No | Lógica de Cómputo |
| `target_model_id` | `Many2one` | No | Modelo Relacional |
| `target_column_id` | `Many2one` | No | Columna a Sumar (Para Sumatoria Vertical) |
| `domain` | `Char` | No | Dominio |
| `option_ids` | `One2many` | No | Opciones (Lista) |
| `column_ids` | `One2many` | No | Columnas (Tabla Compuesta) |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|
| `_auto_init()` | `@api.model` | `self` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Gestión de Cuotas de Compromiso y Desembolso](../../sigecof_cuotas_compromiso_desembolso.md)
- [Sistema Integrado SIGESP y Matriz de Integración](../../sigesp_manual_general_integracion.md)
