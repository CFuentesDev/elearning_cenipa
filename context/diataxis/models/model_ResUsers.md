---
title: "Modelo ORM: ResUsers"
type: reference
date: 2026-09-14
tags: [reference, odoo, model, custom_quiz_elearning]
status: active
---

# 🗄️ Modelo ORM: `ResUsers`

> **Ubicación:** [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md) | **Clase Python:** `ResUsers`

## 📌 Descripción
Modelo ORM Odoo

---

## 📐 Tabla de Campos
| Campo | Tipo | Requerido | Etiqueta |
|---|---|---|---|
| `is_tutor` | `Boolean` | No | Es Tutor |
| `tutor_course_ids` | `Many2many` | No | Cursos a tutorar |
| `slide_participant_ids` | `Many2many` | No | Participantes asignados |
| `tutor_state_ids` | `Many2many` | No | Estados Asignados (Tutor) |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|
| `_canonicalize_state_id()` | `@api.model` | `self`, `state_id` |
| `_get_allowed_and_equivalent_state_ids()` | `@api.model` | `self`, `user` |
| `create()` | `@api.model` | `self`, `vals` |
| `write()` | N/A | `self`, `vals` |
| `_limpiar_y_forzar_grupos_tutor()` | N/A | `self` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Especificación Técnica: Plantilla Oficial y Formato Base de Proyectos](../../project_template_specification.md)
- [Solución a Columna Inexistente tras git pull en Odoo](../../odoo_module_upgrade_troubleshooting.md)
- [Índice General de Documentación](../../index.md)
