---
title: "Modelo ORM: cenipa.student.document"
type: reference
date: 2026-10-26
tags: [reference, odoo, model, custom_quiz_elearning]
status: active
---

# 🗄️ Modelo ORM: `cenipa.student.document`

> **Ubicación:** [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md) | **Clase Python:** `CenipaStudentDocument`

## 📌 Descripción
Documento Probatorio de Estudiante CENIPA

---

## 📐 Tabla de Campos
| Campo | Tipo | Requerido | Etiqueta |
|---|---|---|---|
| `partner_id` | `Many2one` | **Sí** | Estudiante / Participante |
| `document_type_id` | `Many2one` | **Sí** | Tipo de Documento |
| `attachment_id` | `Many2one` | **Sí** | Archivo Adjunto |
| `attachment_datas` | `Binary` | No | Datos del Archivo |
| `attachment_mimetype` | `Char` | No | Tipo MIME |
| `file_name` | `Char` | No | Nombre del Archivo |
| `file_size` | `Integer` | No | Tamaño (Bytes) |
| `partner_state_id` | `Many2one` | No | Estado / Región |
| `partner_vat` | `Char` | No | Cédula / Identificación |
| `channel_ids` | `Many2many` | No | Cursos Inscritos |
| `upload_date` | `Datetime` | No | Fecha de Carga |
| `state` | `Selection` | No | Estado |
| `rejection_reason_id` | `Many2one` | No | Motivo de Rechazo Catalogado |
| `rejection_reason` | `Text` | No | Motivo de Rechazo / Observación |
| `reviewed_by` | `Many2one` | No | Revisado por |
| `review_date` | `Datetime` | No | Fecha de Revisión |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|
| `_onchange_rejection_reason_id()` | `@api.onchange` | `self` |
| `_compute_partner_vat()` | `@api.depends` | `self` |
| `_compute_channel_ids()` | `@api.depends` | `self` |
| `_search_channel_ids()` | N/A | `self`, `operator`, `value` |
| `action_approve()` | N/A | `self` |
| `action_open_reject_wizard()` | N/A | `self` |
| `action_reject()` | N/A | `self`, `reason`, `rejection_reason_id` |
| `action_reset_pending()` | N/A | `self` |
| `action_download_document()` | N/A | `self` |
| `action_download_student_dossier()` | N/A | `self` |
| `action_download_selected_dossiers()` | N/A | `self` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Modelo `cenipa.student.document.rejection.reason`](model_cenipa_student_document_rejection_reason.md)
- [Modelo `cenipa.student.document.reject.wizard`](model_cenipa_student_document_reject_wizard.md)
- [Onboarding Rápido y Gatekeeper de Ficha del Estudiante](../explanation_quick_signup_and_student_gatekeeper.md)
- [Especificación Técnica: Plantilla Oficial y Formato Base de Proyectos](../../project_template_specification.md)
