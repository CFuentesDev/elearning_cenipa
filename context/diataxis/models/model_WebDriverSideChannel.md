---
title: "Modelo ORM: WebDriverSideChannel"
type: reference
date: 2026-09-25
tags: [reference, odoo, model, web_drivers]
status: active
---

# 🗄️ Modelo ORM: `WebDriverSideChannel`

> **Ubicación:** [← Volver al Módulo web_drivers](../modules/module_web_drivers.md) | **Clase Python:** `WebDriverSideChannel`

## 📌 Descripción
web_drivers.side_channel

---

## 📐 Tabla de Campos
| Campo | Tipo | Requerido | Etiqueta |
|---|---|---|---|
| `partner_user_id` | `Many2one` | No | Usuario |
| `partner_id_vat` | `Char` | No | VAT |
| `partner_birthdate` | `Date` | No | Fecha de Nacimiento |
| `partner_state_id` | `Many2one` | No | Estado |
| `partner_municipality_id` | `Many2one` | No | Municipio |
| `partner_parish_id` | `Many2one` | No | Parroquia |
| `partner_ethnic_group_id` | `Many2one` | No | Grupo Étnico |
| `partner_phone` | `Char` | No | Teléfono |
| `partner_image_1920` | `Image` | No |  |
| `partner_street` | `Char` | No |  |
| `partner_city` | `Char` | No |  |
| `partner_country_id` | `Many2one` | No |  |
| `partner_zip` | `Char` | No |  |
| `partner_function` | `Char` | No | Puesto de trabajo |
| `partner_mobile` | `Char` | No | Móvil |
| `partner_website` | `Char` | No | Sitio web |
| `partner_title` | `Many2one` | No | Título |
| `partner_category_id` | `Many2many` | No | Etiquetas |
| `partner_edad` | `Integer` | No | Edad |
| `partner_sexo` | `Selection` | No | Sexo |
| `partner_educacion` | `Selection` | No | Educación |
| `partner_estatus_educacional` | `Selection` | No | Estatus Educacional |
| `partner_ocupacion` | `Selection` | No | Ocupación |
| `partner_ente_adscripcion` | `Selection` | No | Ente de adscripción |
| `partner_estatus_laboral` | `Selection` | No | Estatus Laboral |


---

## 💻 Firmas de Métodos
| Método | Decoradores | Argumentos |
|---|---|---|
| `name_get()` | N/A | `self` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo web_drivers](../modules/module_web_drivers.md)
- [Gestión de Cuotas de Compromiso y Desembolso](../../sigecof_cuotas_compromiso_desembolso.md)
- [Sistema Integrado SIGESP y Matriz de Integración](../../sigesp_manual_general_integracion.md)
