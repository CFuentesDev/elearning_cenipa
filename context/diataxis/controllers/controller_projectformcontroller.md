---
title: "Controlador REST: ProjectFormController"
type: reference
date: 2026-10-26
tags: [reference, odoo, controller, custom_quiz_elearning]
status: active
---

# ⚡ Controlador REST: `ProjectFormController`

> **Ubicación:** [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)

## 📌 Descripción
Controlador HTTP REST del módulo `custom_quiz_elearning`.

---

## 💻 Endpoints y Métodos HTTP
| Método / Endpoint | Decoradores | Argumentos |
|---|---|---|
| `_validate_form_data()` | N/A | `self`, `project`, `data`, `composite_data` |
| `_check_project_access()` | N/A | `self`, `project` |
| `get_form_schema()` | `@http.route` | `self`, `project_id`, `phase_id` |
| `submit_form_data()` | `@http.route` | `self`, `project_id`, `data`, `composite_data`, `phase_id` |
| `submit_deliverable()` | `@http.route` | `self`, `project_id`, `phase_id` |
| `get_native_options()` | `@http.route` | `self`, `model`, `domain` |
| `get_native_data()` | `@http.route` | `self`, `project_id` |
| `submit_native_data()` | `@http.route` | `self`, `project_id`, `data` |
| `create_product()` | `@http.route` | `self`, `name`, `uom_category_id`, `list_price` |
| `download_project_report_pdf()` | `@http.route` | `self`, `project_id`, `docids`, `download` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Protocolo de Sincronización](../explanation_offline_sync_protocol.md)
