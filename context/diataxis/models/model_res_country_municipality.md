---
title: "Modelo ORM: res.country.municipality"
type: reference
date: 2026-09-29
tags: [reference, odoo, model, web_drivers]
status: active
---

# 🗄️ Modelo ORM: `res.country.municipality`

> **Ubicación:** [← Volver al Módulo web_drivers](../modules/module_web_drivers.md) | **Clase Python:** `ResMunicipality`

## 📌 Descripción
Registro Municipality

---

## 📐 Tabla de Campos
| Campo | Tipo | Requerido | Etiqueta |
|---|---|---|---|
| `name` | `Char` | No |  |
| `cne_municipality_code` | `Char` | No | ID del Municipio |
| `state_id` | `Many2one` | No | Estado |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|
| `create()` | `@api.model_create_multi` | `self`, `vals_list` |
| `write()` | N/A | `self`, `vals` |
| `unlink()` | N/A | `self` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo web_drivers](../modules/module_web_drivers.md)
- [Gestión de Cuotas de Compromiso y Desembolso](../../sigecof_cuotas_compromiso_desembolso.md)
- [Sistema Integrado SIGESP y Matriz de Integración](../../sigesp_manual_general_integracion.md)
