---
title: "Modelo ORM: ResPartner"
type: reference
date: 2026-08-24
tags: [reference, odoo, model, custom_quiz_elearning]
status: active
---

# 🗄️ Modelo ORM: `ResPartner`

> **Ubicación:** [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md) | **Clase Python:** `ResPartner`

## 📌 Descripción
Modelo ORM Odoo

---

## 📐 Tabla de Campos
| Campo | Tipo | Requerido | Etiqueta |
|---|---|---|---|
| `emergency_contact_name` | `Char` | No | Nombre de Contacto de Emergencia |
| `emergency_contact_phone` | `Char` | No | Teléfono de Emergencia |
| `cenipa_id_card_prefix` | `Selection` | No | Tipo de Identificación |
| `cenipa_id_card` | `Char` | No | Número de Cédula / Identificación |
| `cenipa_birthdate` | `Date` | No | Fecha de Nacimiento |
| `cenipa_gender` | `Selection` | No | Género |
| `cenipa_profession` | `Char` | No | Profesión u Ocupación |
| `cenipa_institution` | `Char` | No | Institución / Organización / CONPPA |
| `cenipa_academic_level` | `Selection` | No | Nivel de Instrucción |
| `cenipa_student_document_ids` | `One2many` | No | Documentos y Recaudos Estudiantiles |
| `cenipa_documents_approved_count` | `Integer` | No | Documentos Aprobados |
| `cenipa_documents_pending_count` | `Integer` | No | Documentos Pendientes |
| `cenipa_documents_rejected_count` | `Integer` | No | Documentos Rechazados |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|
| `_compute_document_status()` | `@api.depends` | `self` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Wiki Index](../../index.md)
- [Index Wiki](../../index.md)
