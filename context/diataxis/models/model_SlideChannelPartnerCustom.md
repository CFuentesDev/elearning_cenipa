---
title: "Modelo ORM: SlideChannelPartnerCustom"
type: reference
date: 2026-11-10
tags: [reference, odoo, model, custom_quiz_elearning]
status: active
---

# 🗄️ Modelo ORM: `SlideChannelPartnerCustom`

> **Ubicación:** [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md) | **Clase Python:** `SlideChannelPartnerCustom`

## 📌 Descripción
Modelo ORM Odoo

---

## 📐 Tabla de Campos
| Campo | Tipo | Requerido | Etiqueta |
|---|---|---|---|
| `academic_record_ids` | `Many2many` | No | Registro Académico |
| `student_document_ids` | `One2many` | No | Recaudos del Estudiante |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|
| `action_download_partner_dossier()` | N/A | `self` |
| `action_download_selected_partners_dossiers()` | N/A | `self` |
| `_compute_academic_record_ids()` | N/A | `self` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Gestión de Cuotas de Compromiso y Desembolso](../../sigecof_cuotas_compromiso_desembolso.md)
- [Sistema Integrado SIGESP y Matriz de Integración](../../sigesp_manual_general_integracion.md)
