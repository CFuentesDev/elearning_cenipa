---
title: "Controlador REST: CenipaStudentPortal"
type: reference
date: 2026-09-20
tags: [reference, odoo, controller, custom_quiz_elearning]
status: active
---

# ⚡ Controlador REST: `CenipaStudentPortal`

> **Ubicación:** [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)

## 📌 Descripción
Controlador HTTP REST del módulo `custom_quiz_elearning`.

---

## 💻 Endpoints y Métodos HTTP
| Método / Endpoint | Decoradores | Argumentos |
|---|---|---|
| `account()` | `@http.route` | `self` |
| `_prepare_home_portal_values()` | N/A | `self`, `counters` |
| `portal_my_student_profile()` | `@http.route` | `self` |
| `portal_update_student_profile()` | `@http.route` | `self` |
| `portal_upload_student_document()` | `@http.route` | `self` |
| `portal_delete_student_document()` | `@http.route` | `self`, `doc_id` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Especificación Técnica: Plantilla Oficial y Formato Base de Proyectos](../../project_template_specification.md)
- [Índice General de Documentación](../../index.md)
