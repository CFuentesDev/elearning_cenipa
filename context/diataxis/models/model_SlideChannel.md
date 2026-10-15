---
title: "Modelo ORM: SlideChannel"
type: reference
date: 2026-10-15
tags: [reference, odoo, model, custom_quiz_elearning]
status: active
---

# 🗄️ Modelo ORM: `SlideChannel`

> **Ubicación:** [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md) | **Clase Python:** `SlideChannel`

## 📌 Descripción
Modelo ORM Odoo

---

## 📐 Tabla de Campos
| Campo | Tipo | Requerido | Etiqueta |
|---|---|---|---|
| `restrict_sequence` | `Boolean` | No | Forzar Prelación |
| `project_phase_ids` | `Many2many` | No | Fases del Proyecto Dummy |
| `custom_has_pending_request` | `Boolean` | No | Tiene solicitud pendiente |
| `project_template_id` | `Many2one` | No | Plantilla de Formulario Dinámico |
| `continuous_delivery_mode` | `Boolean` | No | Habilitar Entrega Continua de Fases |
| `academic_hours` | `Integer` | No | Horas Académicas |
| `student_document_count` | `Integer` | No | Expedientes de Participantes |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|
| `_compute_student_document_count()` | N/A | `self` |
| `action_view_student_dossiers()` | N/A | `self` |
| `action_download_channel_dossiers()` | N/A | `self` |
| `_compute_custom_has_pending_request()` | N/A | `self` |
| `_get_default_enroll_msg()` | N/A | `self` |
| `action_fix_slide_sections()` | N/A | `self` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Gestión de Cuotas de Compromiso y Desembolso](../../sigecof_cuotas_compromiso_desembolso.md)
- [Sistema Integrado SIGESP y Matriz de Integración](../../sigesp_manual_general_integracion.md)
