---
title: "MOC: Ecosistema Móvil app_cenipa y Arquitectura Offline-First"
type: explanation
domain: mobile
date: 2026-09-21
status: active
tags: [moc, flutter, mobile, objectbox, offline, fcm, sync]
---

# 📱 Mapa de Contenido: Ecosistema Móvil `app_cenipa` (Offline-First)

> **Pórtico Temático:** Centraliza la arquitectura de la aplicación móvil institucional Flutter, almacenamiento local ObjectBox, sincronización atómica con Odoo 18 y notificaciones Push en tiempo real.

---

## 🏛️ 1. Arquitectura y Estándares
* [Módulo Flutter: `app_cenipa`](../diataxis/modules/module_app_cenipa.md)
* [Modelos del Cliente Flutter](../diataxis/reference_flutter_client_models.md)
* [Catálogo de 92 Procesos de Negocio](../diataxis/catalogo_92_procesos_cenipa.md)
* [Agrupación de Procesos y Módulos](../diataxis/agrupacion_92_procesos_modulos_cenipa.md)

---

## 💾 2. Capa de Datos y Persistencia Local (ObjectBox)
* **Modelos de Operaciones:**
  * [Entidad `TicketEntity`](../diataxis/models/entity_ticketentity.md)
  * [Entidad `ActivityEntity`](../diataxis/models/entity_activityentity.md)
  * [Entidad `SupportTeamEntity`](../diataxis/models/entity_supportteamentity.md)
  * [Entidad `TicketCategoryEntity`](../diataxis/models/entity_ticketcategoryentity.md)
  * [Entidad `ContactEntity`](../diataxis/models/entity_contactentity.md)
* **Modelos Biométricos:**
  * [Entidad `BiometricSample`](../diataxis/models/entity_biometricsample.md)
  * [Entidad `Producer`](../diataxis/models/entity_producer.md)

---

## ⚡ 3. Controladores y APIs de Sincronización en Odoo 18
* [Controlador `OperationsController`](../diataxis/controllers/controller_operationscontroller.md): Sincronización de tickets y actividades `/api/v1/operations/sync`.
* [Controlador `MobileNotificationController`](../diataxis/controllers/controller_mobilenotificationcontroller.md): Registro de tokens FCM y lectura de avisos.
* [Controlador `CatalogController`](../diataxis/controllers/controller_catalogcontroller.md): Catálogos biológicos y operativos.
* [Controlador `AuthController`](../diataxis/controllers/controller_authcontroller.md): Sesión y tokens JWT.

---

## 🔗 Enlaces Cruzados con otros MOCs
* [MOC Investigación Pesquera](moc_investigacion_pesquera.md): Muestreo de campo en embarcaciones.
* [MOC Operaciones e Infraestructura](moc_operaciones_infraestructura.md): Mesa de ayuda móvil y chat en tiempo real.
* [Catálogo de Tracks de Desarrollo (SDD)](../tracks/index.md)
* [Track 001: Sincronización de Tickets en Tiempo Real](../tracks/001_notificaciones_tickets_tiempo_real/spec.md)
* [Reglas de Negocio Globales](../business_rules.md)
* [Catálogo Principal](../index.md)
