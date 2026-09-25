---
title: "Controlador REST: AuthSignupHomeVat"
type: reference
date: 2026-09-25
tags: [reference, odoo, controller, web_drivers]
status: active
---

# ⚡ Controlador REST: `AuthSignupHomeVat`

> **Ubicación:** [← Volver al Módulo web_drivers](../modules/module_web_drivers.md)

## 📌 Descripción
Controlador HTTP REST del módulo `web_drivers`.

---

## 💻 Endpoints y Métodos HTTP
| Método / Endpoint | Decoradores | Argumentos |
|---|---|---|
| `web_login()` | `@http.route` | `self`, `redirect` |
| `web_auth_reset_password()` | `@http.route` | `self` |
| `_prepare_signup_values()` | N/A | `self`, `qcontext` |
| `web_auth_signup()` | `@http.route` | `self` |


---

## 🔗 Enlaces Cruzados Relacionados
- [← Volver al Módulo web_drivers](../modules/module_web_drivers.md)
- [Protocolo de Sincronización](../explanation_offline_sync_protocol.md)
