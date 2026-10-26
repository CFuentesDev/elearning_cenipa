---
title: "Modelo ORM: ResPartner"
type: reference
date: 2026-10-26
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
| `cenipa_first_name` | `Char` | No | Primer Nombre |
| `cenipa_middle_name` | `Char` | No | Segundo Nombre |
| `cenipa_last_name` | `Char` | No | Primer Apellido |
| `cenipa_second_last_name` | `Char` | No | Segundo Apellido |
| `emergency_contact_name` | `Char` | No | Nombre de Contacto de Emergencia |
| `emergency_contact_phone` | `Char` | No | Teléfono de Emergencia |
| `cenipa_id_card_prefix` | `Selection` | No | Tipo de Identificación |
| `cenipa_id_card` | `Char` | No | Número de Cédula / Identificación |
| `cenipa_birthdate` | `Date` | No | Fecha de Nacimiento |
| `cenipa_gender` | `Selection` | No | Sexo |
| `cenipa_profession` | `Char` | No | Profesión u Ocupación |
| `cenipa_ente_adscripcion` | `Selection` | No | Ente de Adscripción |
| `cenipa_institution` | `Char` | No | Institución / Organización / CONPPA |
| `cenipa_academic_level` | `Selection` | No | Nivel de Instrucción |
| `cenipa_student_document_ids` | `One2many` | No | Documentos y Recaudos Estudiantiles |
| `cenipa_documents_approved_count` | `Integer` | No | Documentos Aprobados |
| `cenipa_documents_pending_count` | `Integer` | No | Documentos Pendientes |
| `cenipa_documents_rejected_count` | `Integer` | No | Documentos Rechazados |
| `is_student_profile_completed` | `Boolean` | No | Ficha de Estudiante Completada |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|
| `_compute_document_status()` | `@api.depends` | `self` |
| `get_missing_student_profile_fields()` | N/A | `self` |
| `_compute_is_student_profile_completed()` | `@api.depends` | `self` |
| `action_download_student_dossier()` | N/A | `self` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Gestión de Cuotas de Compromiso y Desembolso](../../sigecof_cuotas_compromiso_desembolso.md)
- [Sistema Integrado SIGESP y Matriz de Integración](../../sigesp_manual_general_integracion.md)
