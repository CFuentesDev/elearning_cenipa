---
title: "Modelo ORM: slide.quiz.attempt"
type: reference
date: 2026-08-11
tags: [reference, odoo, model, custom_quiz_elearning]
status: active
---

# 🗄️ Modelo ORM: `slide.quiz.attempt`

> **Ubicación:** [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md) | **Clase Python:** `SlideQuizAttempt`

## 📌 Descripción
Intento de Quiz eLearning

---

## 📐 Tabla de Campos
| Campo | Tipo | Requerido | Etiqueta |
|---|---|---|---|
| `slide_id` | `Many2one` | **Sí** | Diapositiva |
| `partner_id` | `Many2one` | **Sí** | Estudiante |
| `quiz_answer_id` | `Many2one` | No | Respuesta Seleccionada |
| `is_correct` | `Boolean` | No | ¿Correcto? |
| `attempt_date` | `Datetime` | No | Fecha del Intento |
| `text_value` | `Text` | No | Respuesta Seleccionada |
| `channel_id` | `Many2one` | No | Curso |
| `question_id` | `Many2one` | No | Pregunta |
| `attempt_number` | `Integer` | No | Número de Intento |
| `slide_partner_id` | `Many2one` | No | Registro de Curso del Usuario |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|
| `_compute_text_value()` | `@api.depends` | `self` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Gestión de Cuotas de Compromiso y Desembolso](../../sigecof_cuotas_compromiso_desembolso.md)
- [Sistema Integrado SIGESP y Matriz de Integración](../../sigesp_manual_general_integracion.md)
