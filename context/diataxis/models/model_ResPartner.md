---
title: "Modelo ORM: ResPartner"
type: reference
date: 2026-10-15
tags: [reference, odoo, model, web_drivers]
status: active
---

# 🗄️ Modelo ORM: `ResPartner`

> **Ubicación:** [← Volver al Módulo web_drivers](../modules/module_web_drivers.md) | **Clase Python:** `ResPartner`

## 📌 Descripción
Modelo ORM Odoo

---

## 📐 Tabla de Campos
| Campo | Tipo | Requerido | Etiqueta |
|---|---|---|---|
| `user_id` | `Many2one` | No |  |
| `user_country_id` | `Many2one` | No | País del Usuario |
| `user_state_id` | `Many2one` | No | Estado del Usuario |
| `user_municipality_id` | `Many2one` | No | Municipio del Usuario |
| `user_parish_id` | `Many2one` | No | Parroquia del Usuario |
| `user_ethnic_group_id` | `Many2one` | No | Grupo Étnico |
| `user_sex` | `Selection` | No | Sexo |
| `user_edu_sel` | `Selection` | No | Educación |
| `user_edu_status_sel` | `Selection` | No | Estatus Educacional |
| `user_work_state` | `Selection` | No | Estatus Laboral |
| `user_ocupation_sel` | `Selection` | No | Ocupación |
| `user_entity_sel` | `Selection` | No | Ente de Adscripción |
| `user_dob` | `Date` | No | Fecha Nacimiento del Usuario |
| `user_age` | `Integer` | No | Edad del Usuario |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|
| `_compute_user_id()` | N/A | `self` |
| `_search_user_id()` | N/A | `self`, `operator`, `value` |
| `check_vat()` | `@api.constrains` | `self` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo web_drivers](../modules/module_web_drivers.md)
- [Gestión de Cuotas de Compromiso y Desembolso](../../sigecof_cuotas_compromiso_desembolso.md)
- [Sistema Integrado SIGESP y Matriz de Integración](../../sigesp_manual_general_integracion.md)
