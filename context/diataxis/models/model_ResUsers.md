---
title: "Modelo ORM: ResUsers"
type: reference
date: 2026-10-15
tags: [reference, odoo, model, web_drivers]
status: active
---

# 🗄️ Modelo ORM: `ResUsers`

> **Ubicación:** [← Volver al Módulo web_drivers](../modules/module_web_drivers.md) | **Clase Python:** `ResUsers`

## 📌 Descripción
Modelo ORM Odoo

---

## 📐 Tabla de Campos
| Campo | Tipo | Requerido | Etiqueta |
|---|---|---|---|
| `custom_sex` | `Selection` | No |  |
| `custom_dob` | `Date` | No | Fecha de nacimiento |
| `age` | `Integer` | No | Edad |
| `custom_country_id` | `Many2one` | No | Country |
| `custom_state_id` | `Many2one` | No | Estado |
| `secondary_state_ids` | `Many2many` | No | Estados Secundarios |
| `custom_municipality_id` | `Many2one` | No | Municipio |
| `custom_parish_id` | `Many2one` | No | Parroquia |
| `custom_ethnic_group_id` | `Many2one` | No | Grupo Étnico |
| `edu_sel` | `Selection` | No |  |
| `edu_status_sel` | `Selection` | No | Estatus Educacional |
| `work_state` | `Selection` | No |  |
| `ocupation_sel` | `Selection` | No |  |
| `entity_sel` | `Selection` | No |  |
| `referal_sel` | `Selection` | No |  |
| `doc_type` | `Selection` | No | Tipo de Documento |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|
| `_check_logical_dob()` | `@api.constrains` | `self` |
| `_compute_age()` | `@api.depends` | `self` |
| `_check_unique_vat()` | `@api.constrains` | `self` |
| `_check_unique_phone()` | `@api.constrains` | `self` |
| `_signup_create_user()` | `@api.model` | `self`, `values` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo web_drivers](../modules/module_web_drivers.md)
- [Gestión de Cuotas de Compromiso y Desembolso](../../sigecof_cuotas_compromiso_desembolso.md)
- [Sistema Integrado SIGESP y Matriz de Integración](../../sigesp_manual_general_integracion.md)
