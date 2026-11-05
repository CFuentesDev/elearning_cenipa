---
title: "Modelo ORM: cenipa.student.document.rejection.reason"
type: reference
date: 2026-11-05
tags: [reference, odoo, model, custom_quiz_elearning]
status: active
---

# 🗄️ Modelo ORM: `cenipa.student.document.rejection.reason`

> **Ubicación:** [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md) | **Clase Python:** `CenipaStudentDocumentRejectionReason`

## 📌 Descripción
Motivo de Rechazo de Documento Estudiantil CENIPA

---

## 📐 Tabla de Campos
| Campo | Tipo | Requerido | Etiqueta |
|---|---|---|---|
| `name` | `Char` | **Sí** | Motivo de Rechazo |
| `code` | `Char` | No | Código |
| `sequence` | `Integer` | No | Secuencia |
| `description` | `Text` | **Sí** | Explicación / Instrucción Sugerida para el Estudiante |
| `document_type_ids` | `Many2many` | No | Aplica a Tipos de Documento |
| `active` | `Boolean` | No | Activo |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Gestión de Cuotas de Compromiso y Desembolso](../../sigecof_cuotas_compromiso_desembolso.md)
- [Sistema Integrado SIGESP y Matriz de Integración](../../sigesp_manual_general_integracion.md)
