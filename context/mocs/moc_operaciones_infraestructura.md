---
title: "MOC: Operaciones, Soporte, Ciberseguridad e Infraestructura"
type: explanation
domain: helpdesk
date: 2026-09-21
status: active
tags: [moc, helpdesk, operaciones, soporte, infraestructura, seguridad, suscerte, kuma]
---

# 🛡️ Mapa de Contenido: Operaciones, Mesa de Ayuda e Infraestructura

> **Pórtico Temático:** Centraliza la documentación de asistencia técnica (Helpdesk), chat en tiempo real, actividades de campo institucionales, auditorías de seguridad del Estado y monitoreo de alta disponibilidad.

---

## 🔧 1. Mesa de Ayuda, Gestión Documental e Inteligencia Artificial
* [Modelo ORM: `HelpdeskTicket`](../diataxis/models/model_HelpdeskTicket.md)
* [Módulo Odoo: `helpdesk_mgmt`](../diataxis/modules/module_helpdesk_mgmt.md)
* [Módulo Odoo: `cenipa_actividades_helpdesk`](../diataxis/modules/module_cenipa_actividades_helpdesk.md)
* [Módulo Odoo: `cenipa_actividades`](../diataxis/modules/module_cenipa_actividades.md)
* [Módulo Odoo: `correspondence`](../diataxis/modules/module_correspondence.md)
* [Módulo Odoo: `correspondence_dms`](../diataxis/modules/module_correspondence_dms.md)
* [Módulo Odoo: `dms`](../diataxis/modules/module_dms.md)
* [Módulo Odoo: `dms_field`](../diataxis/modules/module_dms_field.md)
* [Módulo Odoo: `hr_dms_field`](../diataxis/modules/module_hr_dms_field.md)
* [Módulo Odoo: `chatbot_nlu`](../diataxis/modules/module_chatbot_nlu.md)
* [Motor IA Rasa: `cenipa_rasa`](../diataxis/modules/module_cenipa_rasa.md)
* [Módulo Odoo: `website_cenipa`](../diataxis/modules/module_website_cenipa.md)
* [Módulo Odoo: `cenipa_news_api`](../diataxis/modules/module_cenipa_news_api.md)
* [Controlador REST: `OperationsController`](../diataxis/controllers/controller_operationscontroller.md)
* [Entidad Flutter: `TicketEntity`](../diataxis/models/entity_ticketentity.md)
* **Flujo de Tickets y Chat en Vivo:**
  * Sincronización inmediata al abrir el módulo (`TicketsListScreen`).
  * Notificaciones FCM automáticas y privadas (1 a 1).
  * Recordatorios periódicos en Odoo (`ir_cron_ticket_reminders` cada 15m y 1h).
  * Sondeo activo de 3.5s y UI sin parpadeo.

---

## 📋 2. Actividades de Campo Institucionales
* [Entidad Flutter: `ActivityEntity`](../diataxis/models/entity_activityentity.md)
* [Módulo Odoo: `cenipa_actividades`](../diataxis/modules/module_cenipa_actividades.md)
* [Módulo Odoo: `cenipa_actividades_helpdesk`](../diataxis/modules/module_cenipa_actividades_helpdesk.md)

---

## 🔒 3. Ciberseguridad, Marco Legal e Infraestructura
* [Auditoría de Ciberseguridad SUSCERTE (2026)](../auditoria_ciberseguridad_suscerte_2026.md)
* [Análisis de la Ley de Infogobierno (Gaceta Oficial 40.274)](../analisis_profundo_ley_infogobierno_venezuela.md)
* [Análisis del Plan de la Patria 7T 2025-2031](../analisis_plan_patria_7t_2025_2031.md)
* **Arquitectura de Monitoreo Proactivo:**
  * Integración de Webhooks con Uptime Kuma hacia Odoo 18.
  * Canal de sonido de alerta crítica `cenipa_urgent_alerts_v2`.

---

## 🔗 Enlaces Cruzados con otros MOCs
* [MOC Ecosistema Móvil](moc_mobile_offline.md): Notificaciones Push FCM y cliente móvil.
* [MOC Gestión ERP y SIGESP](moc_gestion_erp_sigesp.md): Integración con recursos de la institución.
* [Catálogo de Tracks de Desarrollo (SDD)](../tracks/index.md)
* [Track 001: Sincronización de Tickets en Tiempo Real](../tracks/001_notificaciones_tickets_tiempo_real/spec.md)
* [Track 002: Carga de Pesos y Reglas de IA en Odoo](../tracks/002_carga_pesos_reglas_ia_odoo/spec.md)
* [Reglas de Negocio Globales](../business_rules.md)
* [Catálogo Principal](../index.md)
