---
title: "Modelo ORM: slide.project.deliverable"
type: reference
date: 2026-11-10
tags: [reference, odoo, model, custom_quiz_elearning]
status: active
---

# 🗄️ Modelo ORM: `slide.project.deliverable`

> **Ubicación:** [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md) | **Clase Python:** `SlideProjectDeliverable`

## 📌 Descripción
Entregable del Proyecto

---

## 📐 Tabla de Campos
| Campo | Tipo | Requerido | Etiqueta |
|---|---|---|---|
| `project_id` | `Many2one` | No | Proyecto |
| `project_channel_id` | `Many2one` | No |  |
| `project_template_id` | `Many2one` | No | Plantilla del Proyecto |
| `phase_id` | `Many2one` | **Sí** | Fase del Proyecto |
| `author_id` | `Many2one` | No | Autor de la Carga |
| `file_data` | `Binary` | **Sí** | Archivo Adjunto |
| `file_name` | `Char` | No | Nombre del Archivo |
| `corrected_file_data` | `Binary` | No | Archivo Corregido |
| `corrected_file_name` | `Char` | No | Nombre del Archivo Corregido |
| `delivery_date` | `Datetime` | No | Fecha y Hora de Entrega |
| `state` | `Selection` | No | Estado de Corrección |
| `observations` | `Html` | No | Observaciones |
| `form_value_ids` | `Many2many` | No | Respuestas Simples |
| `composite_row_ids` | `Many2many` | No | Filas de Tablas |
| `tutor_id` | `Many2one` | No | Tutor Evaluador |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|
| `_compute_project_template_id()` | `@api.depends` | `self` |
| `_compute_filtered_values()` | `@api.depends` | `self` |
| `_onchange_evaluation_fields()` | `@api.onchange` | `self` |
| `write()` | N/A | `self`, `vals` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Gestión de Cuotas de Compromiso y Desembolso](../../sigecof_cuotas_compromiso_desembolso.md)
- [Sistema Integrado SIGESP y Matriz de Integración](../../sigesp_manual_general_integracion.md)
