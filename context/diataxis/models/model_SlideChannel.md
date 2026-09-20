---
title: "Modelo ORM: SlideChannel"
type: reference
date: 2026-09-20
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


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|
| `_compute_custom_has_pending_request()` | N/A | `self` |
| `_get_default_enroll_msg()` | N/A | `self` |
| `action_fix_slide_sections()` | N/A | `self` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Especificación Técnica: Plantilla Oficial y Formato Base de Proyectos](../../project_template_specification.md)
- [Solución a Columna Inexistente tras git pull en Odoo](../../odoo_module_upgrade_troubleshooting.md)
- [Índice General de Documentación](../../index.md)
