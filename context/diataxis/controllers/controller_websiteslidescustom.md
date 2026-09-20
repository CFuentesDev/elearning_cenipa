---
title: "Controlador REST: WebsiteSlidesCustom"
type: reference
date: 2026-09-20
tags: [reference, odoo, controller, custom_quiz_elearning]
status: active
---

# ⚡ Controlador REST: `WebsiteSlidesCustom`

> **Ubicación:** [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)

## 📌 Descripción
Controlador HTTP REST del módulo `custom_quiz_elearning`.

---

## 💻 Endpoints y Métodos HTTP
| Método / Endpoint | Decoradores | Argumentos |
|---|---|---|
| `slide_quiz_submit()` | `@http.route` | `self`, `slide_id`, `answer_ids` |
| `slide_view()` | `@http.route` | `self`, `slide` |
| `get_last_answers()` | `@http.route` | `self`, `slide_id` |
| `_get_slide_quiz_data()` | N/A | `self`, `slide` |
| `track_video_time()` | `@http.route` | `self`, `slide_id`, `time_watched` |
| `accept_quiz_grade()` | `@http.route` | `self`, `slide_id` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Especificación Técnica: Plantilla Oficial y Formato Base de Proyectos](../../project_template_specification.md)
- [Índice General de Documentación](../../index.md)
