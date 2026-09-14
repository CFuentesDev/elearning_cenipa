---
title: "Modelo ORM: slide.project.form.composite.column"
type: reference
date: 2026-09-14
tags: [reference, odoo, model, custom_quiz_elearning]
status: active
---

# 🗄️ Modelo ORM: `slide.project.form.composite.column`

> **Ubicación:** [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md) | **Clase Python:** `SlideProjectFormCompositeColumn`

## 📌 Descripción
Columna de Tabla Compuesta

---

## 📐 Tabla de Campos
| Campo | Tipo | Requerido | Etiqueta |
|---|---|---|---|
| `field_id` | `Many2one` | **Sí** | Campo Padre |
| `name` | `Char` | **Sí** | Encabezado |
| `sequence` | `Integer` | No |  |
| `column_type` | `Selection` | **Sí** | Tipo de Columna |
| `target_model_id` | `Many2one` | No | Modelo Relacional |
| `parent_column_id` | `Many2one` | No | Columna Padre (Filtro) |
| `dynamic_domain` | `Char` | No | Dominio Dinámico |
| `sequence_format` | `Char` | No | Formato de Secuencia |
| `allow_quick_create` | `Boolean` | No | Permitir crear Productos |
| `is_hidden` | `Boolean` | No | Columna Oculta |
| `related_field_name` | `Char` | No | Campo a Extraer |
| `correlative_field_id` | `Many2one` | No | Tabla Origen (Correlativa) |
| `correlative_column_id` | `Many2one` | No | Columna Origen (Correlativa) |
| `required` | `Boolean` | No | Obligatorio |
| `option_ids` | `One2many` | No | Opciones (Lista) |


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
