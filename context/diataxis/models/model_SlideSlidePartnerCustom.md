---
title: "Modelo ORM: SlideSlidePartnerCustom"
type: reference
date: 2026-09-07
tags: [reference, odoo, model, custom_quiz_elearning]
status: active
---

# 🗄️ Modelo ORM: `SlideSlidePartnerCustom`

> **Ubicación:** [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md) | **Clase Python:** `SlideSlidePartnerCustom`

## 📌 Descripción
Modelo ORM Odoo

---

## 📐 Tabla de Campos
| Campo | Tipo | Requerido | Etiqueta |
|---|---|---|---|
| `slide_type` | `Selection` | No | Tipo |
| `user_grade` | `Float` | No | Calificación |
| `user_attempts` | `Integer` | No | Intentos |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|
| `_compute_academic_data()` | `@api.depends` | `self` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Diagnóstico y Corrección de Quizzes sin Calificación](../../quiz_video_fix.md)
- [Generación Masiva de Calificaciones (SQL)](../../quiz_promediation_sql.md)
