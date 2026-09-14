---
title: "Modelo ORM: slide.project.phase"
type: reference
date: 2026-09-14
tags: [reference, odoo, model, custom_quiz_elearning]
status: active
---

# 🗄️ Modelo ORM: `slide.project.phase`

> **Ubicación:** [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md) | **Clase Python:** `SlideProjectPhase`

## 📌 Descripción
Fase del Proyecto

---

## 📐 Tabla de Campos
| Campo | Tipo | Requerido | Etiqueta |
|---|---|---|---|
| `sequence` | `Integer` | No | Secuencia |
| `name` | `Char` | **Sí** | Nombre de la Fase |
| `instruction` | `Text` | No | Instrucciones |
| `instruction_file_ids` | `Many2many` | No | Archivos de Instrucciones |
| `template_id` | `Many2one` | No | Plantilla |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|
| `create()` | `@api.model_create_multi` | `self`, `vals_list` |
| `write()` | N/A | `self`, `vals` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Especificación Técnica: Plantilla Oficial y Formato Base de Proyectos](../../project_template_specification.md)
- [Solución a Columna Inexistente tras git pull en Odoo](../../odoo_module_upgrade_troubleshooting.md)
- [Índice General de Documentación](../../index.md)
