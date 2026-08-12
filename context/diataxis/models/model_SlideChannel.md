---
title: "Modelo ORM: SlideChannel"
type: reference
date: 2026-08-11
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
| `custom_has_pending_request` | `Boolean` | No | Tiene solicitud pendiente |
| `project_template_id` | `Many2one` | No | Plantilla de Formulario Dinámico |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|
| `_compute_custom_has_pending_request()` | N/A | `self` |
| `_get_default_enroll_msg()` | N/A | `self` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Gestión de Cuotas de Compromiso y Desembolso](../../sigecof_cuotas_compromiso_desembolso.md)
- [Sistema Integrado SIGESP y Matriz de Integración](../../sigesp_manual_general_integracion.md)
