---
title: "Modelo ORM: cenipa.student.document.rejection.reason"
type: reference
date: 2026-10-26
tags: [reference, odoo, model, custom_quiz_elearning]
status: active
---

# 🗄️ Modelo ORM: `cenipa.student.document.rejection.reason`

> **Ubicación:** [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md) | **Clase Python:** `CenipaStudentDocumentRejectionReason`

## 📌 Descripción
Motivo de Rechazo de Documento Estudiantil CENIPA

---

## 📐 Tabla de Campos
| Campo | Tipo | Requerido | Etiqueta |
|---|---|---|---|
| `name` | `Char` | **Sí** | Motivo de Rechazo |
| `code` | `Char` | No | Código |
| `sequence` | `Integer` | No | Secuencia |
| `description` | `Text` | **Sí** | Explicación / Instrucción Sugerida para el Estudiante |
| `document_type_ids` | `Many2many` | No | Aplica a Tipos de Documento |
| `active` | `Boolean` | No | Activo |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Modelo `cenipa.student.document`](model_cenipa_student_document.md)
- [Modelo `cenipa.student.document.reject.wizard`](model_cenipa_student_document_reject_wizard.md)
- [Onboarding Rápido y Gatekeeper de Ficha del Estudiante](../explanation_quick_signup_and_student_gatekeeper.md)
