---
title: "Modelo ORM: slide.quiz.grade"
type: reference
date: 2026-08-11
tags: [reference, odoo, model, custom_quiz_elearning]
status: active
---

# 🗄️ Modelo ORM: `slide.quiz.grade`

> **Ubicación:** [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md) | **Clase Python:** `SlideQuizGrade`

## 📌 Descripción
Calificaciones Finales de Quiz

---

## 📐 Tabla de Campos
| Campo | Tipo | Requerido | Etiqueta |
|---|---|---|---|
| `create_date` | `Datetime` | No | Fecha |
| `slide_id` | `Many2one` | **Sí** | Contenido |
| `channel_id` | `Many2one` | No | Curso |
| `partner_id` | `Many2one` | **Sí** | Participante |
| `attempt_count` | `Integer` | No | Intentos |
| `grade` | `Float` | No | Calificación |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|
| `action_migrate_historical_grades_batch()` | `@api.model` | `self` |
| `action_mark_completed_batch()` | `@api.model` | `self` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Gestión de Cuotas de Compromiso y Desembolso](../../sigecof_cuotas_compromiso_desembolso.md)
- [Sistema Integrado SIGESP y Matriz de Integración](../../sigesp_manual_general_integracion.md)
