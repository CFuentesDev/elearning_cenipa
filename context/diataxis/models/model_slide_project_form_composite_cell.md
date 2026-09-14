---
title: "Modelo ORM: slide.project.form.composite.cell"
type: reference
date: 2026-09-14
tags: [reference, odoo, model, custom_quiz_elearning]
status: active
---

# 🗄️ Modelo ORM: `slide.project.form.composite.cell`

> **Ubicación:** [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md) | **Clase Python:** `SlideProjectFormCompositeCell`

## 📌 Descripción
Celda de Tabla Compuesta

---

## 📐 Tabla de Campos
| Campo | Tipo | Requerido | Etiqueta |
|---|---|---|---|
| `row_id` | `Many2one` | **Sí** | Fila |
| `column_id` | `Many2one` | **Sí** | Columna |
| `value_char` | `Char` | No | Texto |
| `value_integer` | `Integer` | No | Entero |
| `value_float` | `Float` | No | Decimal |
| `value_selection_id` | `Many2one` | No | Selección |
| `value_reference` | `Reference` | No | Referencia Many2one |
| `display_value` | `Char` | No | Valor a Mostrar |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|
| `_compute_display_value()` | `@api.depends` | `self` |
| `_get_models()` | `@api.model` | `self` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Especificación Técnica: Plantilla Oficial y Formato Base de Proyectos](../../project_template_specification.md)
- [Solución a Columna Inexistente tras git pull en Odoo](../../odoo_module_upgrade_troubleshooting.md)
- [Índice General de Documentación](../../index.md)
