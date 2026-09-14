---
title: "Modelo ORM: cenipa.student.document"
type: reference
date: 2026-09-14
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
| `upload_date` | `Datetime` | No | Fecha de Carga |
| `state` | `Selection` | No | Estado |
| `rejection_reason` | `Text` | No | Motivo de Rechazo / Observación |
| `reviewed_by` | `Many2one` | No | Revisado por |
| `review_date` | `Datetime` | No | Fecha de Revisión |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|
| `action_approve()` | N/A | `self` |
| `action_reject()` | N/A | `self`, `reason` |
| `action_reset_pending()` | N/A | `self` |
| `action_download_document()` | N/A | `self` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Especificación Técnica: Plantilla Oficial y Formato Base de Proyectos](../../project_template_specification.md)
- [Solución a Columna Inexistente tras git pull en Odoo](../../odoo_module_upgrade_troubleshooting.md)
- [Índice General de Documentación](../../index.md)
