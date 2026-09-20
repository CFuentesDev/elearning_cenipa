---
title: "Modelo ORM: cenipa.student.document.type"
type: reference
date: 2026-09-20
tags: [reference, odoo, model, custom_quiz_elearning]
status: active
---

# 🗄️ Modelo ORM: `cenipa.student.document.type`

> **Ubicación:** [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md) | **Clase Python:** `CenipaStudentDocumentType`

## 📌 Descripción
Tipo de Documento / Recaudo Estudiantil CENIPA

---

## 📐 Tabla de Campos
| Campo | Tipo | Requerido | Etiqueta |
|---|---|---|---|
| `name` | `Char` | **Sí** | Nombre del Documento |
| `code` | `Char` | **Sí** | Código Único |
| `sequence` | `Integer` | No | Secuencia |
| `is_required` | `Boolean` | No | Obligatorio para Estudiantes |
| `description` | `Text` | No | Instrucciones / Descripción |
| `allowed_extensions` | `Char` | No | Extensiones Permitidas |
| `max_size_mb` | `Float` | No | Tamaño Máximo (MB) |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Especificación Técnica: Plantilla Oficial y Formato Base de Proyectos](../../project_template_specification.md)
- [Solución a Columna Inexistente tras git pull en Odoo](../../odoo_module_upgrade_troubleshooting.md)
- [Índice General de Documentación](../../index.md)
