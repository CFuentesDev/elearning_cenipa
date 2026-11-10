---
title: "Modelo ORM: cenipa.exchange.rate"
type: reference
date: 2026-11-10
tags: [reference, odoo, model, custom_quiz_elearning]
status: active
---

# 🗄️ Modelo ORM: `cenipa.exchange.rate`

> **Ubicación:** [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md) | **Clase Python:** `CenipaExchangeRate`

## 📌 Descripción
Tasa de Cambio Oficial (BCV)

---

## 📐 Tabla de Campos
| Campo | Tipo | Requerido | Etiqueta |
|---|---|---|---|
| `name` | `Char` | **Sí** | Descripción / Referencia |
| `date` | `Date` | **Sí** | Fecha |
| `rate` | `Float` | **Sí** | Tasa (Bs. / USD) |
| `source` | `Selection` | **Sí** | Origen de la Tasa |
| `active` | `Boolean` | No | Activo |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|
| `fetch_current_bcv_rate()` | `@api.model` | `self` |
| `action_fetch_bcv_rate()` | N/A | `self` |
| `get_rate_for_date()` | `@api.model` | `self`, `target_date` |
| `create()` | `@api.model_create_multi` | `self`, `vals_list` |
| `write()` | N/A | `self`, `vals` |
| `_sync_projects_exchange_rate()` | N/A | `self` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo custom_quiz_elearning](../modules/module_custom_quiz_elearning.md)
- [Gestión de Cuotas de Compromiso y Desembolso](../../sigecof_cuotas_compromiso_desembolso.md)
- [Sistema Integrado SIGESP y Matriz de Integración](../../sigesp_manual_general_integracion.md)
