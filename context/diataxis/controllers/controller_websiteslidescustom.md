---
title: "Controlador REST: WebsiteSlidesCustom"
type: reference
date: 2026-11-05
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
| `prepare_preview()` | `@http.route` | `self`, `channel_id`, `slide_category`, `url` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Restricciones Nativas y Habilitación de Links Repetidos en eLearning](../explanation_native_slide_duplication_restrictions.md)
- [Protocolo de Sincronización](../explanation_offline_sync_protocol.md)
