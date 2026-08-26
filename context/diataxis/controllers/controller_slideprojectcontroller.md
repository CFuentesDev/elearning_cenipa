---
title: "Controlador REST: SlideProjectController"
type: reference
date: 2026-08-25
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
| `slide_channel_join_http()` | `@http.route` | `self`, `channel_id` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Solución a Errores de Actualización de Módulos](../../odoo_module_upgrade_troubleshooting.md)
- [Diagnóstico y Corrección de Quizzes](../../quiz_video_fix.md)
