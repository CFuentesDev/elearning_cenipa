---
title: "Modelo ORM: cenipa.student.document.reject.wizard"
type: reference
date: 2026-10-26
tags: [reference, odoo, model, custom_quiz_elearning]
status: active
---

# 🗄️ Modelo ORM: `cenipa.student.document.reject.wizard`

> **Ubicación:** [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md) | **Clase Python:** `CenipaStudentDocumentRejectWizard`

## 📌 Descripción
Asistente para Rechazar Documento Estudiantil

---

## 📐 Tabla de Campos
| Campo | Tipo | Requerido | Etiqueta |
|---|---|---|---|
| `document_ids` | `Many2many` | **Sí** | Documentos a Rechazar |
| `document_id` | `Many2one` | No | Documento |
| `is_multi` | `Boolean` | No | Rechazo Múltiple |
| `partner_id` | `Many2one` | No | Estudiante / Participante |
| `document_type_id` | `Many2one` | No | Tipo de Documento |
| `rejection_reason_id` | `Many2one` | No | Motivo de Rechazo Frecuente |
| `rejection_reason` | `Text` | **Sí** | Explicación / Motivo de Rechazo para el Estudiante |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|
| `default_get()` | `@api.model` | `self`, `fields_list` |
| `_compute_single_document()` | `@api.depends` | `self` |
| `_onchange_rejection_reason_id()` | `@api.onchange` | `self` |
| `action_confirm_reject()` | N/A | `self` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Modelo `cenipa.student.document`](model_cenipa_student_document.md)
- [Modelo `cenipa.student.document.rejection.reason`](model_cenipa_student_document_rejection_reason.md)
- [Onboarding Rápido y Gatekeeper de Ficha del Estudiante](../explanation_quick_signup_and_student_gatekeeper.md)
