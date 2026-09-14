---
title: "Modelo ORM: ResPartner"
type: reference
date: 2026-09-14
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


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|
| `_compute_document_status()` | `@api.depends` | `self` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Especificación Técnica: Plantilla Oficial y Formato Base de Proyectos](../../project_template_specification.md)
- [Solución a Columna Inexistente tras git pull en Odoo](../../odoo_module_upgrade_troubleshooting.md)
- [Índice General de Documentación](../../index.md)
