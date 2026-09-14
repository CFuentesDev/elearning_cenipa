---
title: "Modelo ORM: slide.enroll.request"
type: reference
date: 2026-09-14
tags: [reference, odoo, model, custom_quiz_elearning]
status: active
---

# 🗄️ Modelo ORM: `slide.enroll.request`

> **Ubicación:** [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md) | **Clase Python:** `SlideEnrollRequest`

## 📌 Descripción
Solicitud de Inscripción a Curso

---

## 📐 Tabla de Campos
| Campo | Tipo | Requerido | Etiqueta |
|---|---|---|---|
| `name` | `Char` | **Sí** | Referencia |
| `channel_id` | `Many2one` | **Sí** | Curso |
| `user_id` | `Many2one` | **Sí** | Solicitante |
| `request_date` | `Datetime` | **Sí** | Fecha de solicitud |
| `state` | `Selection` | **Sí** | Estado |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|
| `create()` | `@api.model` | `self`, `vals` |
| `action_approve()` | N/A | `self` |
| `action_reject()` | N/A | `self` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Especificación Técnica: Plantilla Oficial y Formato Base de Proyectos](../../project_template_specification.md)
- [Solución a Columna Inexistente tras git pull en Odoo](../../odoo_module_upgrade_troubleshooting.md)
- [Índice General de Documentación](../../index.md)
