---
title: "Modelo ORM: Slide"
type: reference
date: 2026-09-07
tags: [reference, odoo, model, custom_quiz_elearning]
status: active
---

# 🗄️ Modelo ORM: `Slide`

> **Ubicación:** [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md) | **Clase Python:** `Slide`

## 📌 Descripción
Modelo ORM Odoo

---

## 📐 Tabla de Campos
| Campo | Tipo | Requerido | Etiqueta |
|---|---|---|---|
| `quiz_attempt_ids` | `One2many` | No | Historial de Intentos |
| `is_locked_by_sequence` | `Boolean` | No | Bloqueado por Prelación |
| `user_attempts_count` | `Integer` | No | Intentos del Usuario |
| `user_grade` | `Float` | No |  |
| `video_interaction_ids` | `One2many` | No | Tiempos de Interacción |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|
| `_compute_category_id()` | `@api.depends` | `self` |
| `_compute_is_locked_by_sequence()` | `@api.depends` | `self` |
| `_check_can_access_content()` | N/A | `self` |
| `_compute_user_attempts_count()` | N/A | `self` |
| `_compute_user_grade()` | N/A | `self` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Diagnóstico y Solución: TypeError NewId en Ordenamiento de Contenidos](../../troubleshooting_newid_sort_error.md)
- [Diagnóstico y Corrección de Quizzes sin Calificación](../../quiz_video_fix.md)
- [Generación Masiva de Calificaciones (SQL)](../../quiz_promediation_sql.md)
