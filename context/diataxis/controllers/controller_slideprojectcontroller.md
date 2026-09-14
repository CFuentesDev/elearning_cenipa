---
title: "Controlador REST: SlideProjectController"
type: reference
date: 2026-09-14
tags: [reference, odoo, controller, custom_quiz_elearning]
status: active
---

# ⚡ Controlador REST: `SlideProjectController`

> **Ubicación:** [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)

## 📌 Descripción
Controlador HTTP REST del módulo `custom_quiz_elearning`.

---

## 💻 Endpoints y Métodos HTTP
| Método / Endpoint | Decoradores | Argumentos |
|---|---|---|
| `create_project()` | `@http.route` | `self`, `channel_id`, `name`, `description` |
| `action_project()` | `@http.route` | `self`, `channel_id`, `action` |
| `upload_deliverable()` | `@http.route` | `self`, `channel_id`, `project_id`, `phase_id`, `file_upload` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Especificación Técnica: Plantilla Oficial y Formato Base de Proyectos](../../project_template_specification.md)
- [Índice General de Documentación](../../index.md)
