---
title: "MOC: Investigación Pesquera, Biológica y Muestreo en Campo"
type: explanation
domain: pesca
date: 2026-09-21
status: active
tags: [moc, pesca, biologia, sardina, pulpo, tahali, billfish, biometria]
---

# 🐟 Mapa de Contenido: Investigación Pesquera y Biología Marina

> **Pórtico Temático:** Centraliza todo el conocimiento relativo a pesquerías artesanales e industriales, muestreo biométrico, ensayos biológicos, matrices de datos y modelos hidrobiológicos en CENIPA.

---

## 🎯 1. Principales Especies y Pesquerías Monitoreadas
* **Sardina (*Sardinella aurita*):**
  * [Análisis Exhaustivo de Tres Archivos de Sardina](../diataxis/analisis_exhaustivo_tres_archivos_sardina_cenipa.md)
  * [Auditoría de Cobertura Digital de Sardina](../diataxis/auditoria_cobertura_digital_sardina_cenipa.md)
  * [Referencia ETL Matriz Biológica Sucre / Nueva Esparta](../diataxis/reference_etl_biologica_sucre_matriz_sardina_ne.md)
  * [Referencia ETL Desembarque Sardina](../diataxis/reference_etl_sardina_desembarque_sucre_ne.md)
* **Pulpo (*Octopus vulgaris*):**
  * [Referencia ETL Histórico de Pulpo](../diataxis/reference_etl_pulpo_historico.md)
* **Tahalí (*Trichiurus lepturus*):**
  * [Referencia ETL Histórico de Tahalí](../diataxis/reference_etl_tahali_historico.md)
* **Peces de Pico (Billfish - *Istiophoridae*):**
  * [Minuta Técnica y Monitoreo en Los Roques](../diataxis/minuta_reunion_los_roques_territorios_insulares.md)
  * Formulario Asistido y Muestreo en App Móvil (`lib/ui/features/biometric_sample/`)

---

## 🗄️ 2. Modelos ORM y Base de Datos (Odoo 18)
* [Módulo Odoo: `hydrobiological_biometrics`](../diataxis/modules/module_hydrobiological_biometrics.md)
* [Módulo Odoo: `hydrobiological_core`](../diataxis/modules/module_hydrobiological_core.md)
* [Módulo Odoo: `hydrobiological_api`](../diataxis/modules/module_hydrobiological_api.md)
* [Módulo Odoo: `sirena_hydrobiological_biometrics`](../diataxis/modules/module_sirena_hydrobiological_biometrics.md)
* [Módulo Odoo: `cenipa_projects`](../diataxis/modules/module_cenipa_projects.md)
* [Módulo Odoo: `cenipa_redinpesca`](../diataxis/modules/module_cenipa_redinpesca.md)
* [Módulo Odoo: `cenipa_siren_api`](../diataxis/modules/module_cenipa_siren_api.md)
* [Módulo Odoo: `weather_data`](../diataxis/modules/module_weather_data.md)
* [Módulo Odoo: `cenipa_geodivision`](../diataxis/modules/module_cenipa_geodivision.md)
* [Módulo Odoo: `l10n_ve_location`](../diataxis/modules/module_l10n_ve_location.md)

---

## 📱 3. Entidades Móviles en Flutter (ObjectBox)
* [Entidad `BiometricSample`](../diataxis/models/entity_biometricsample.md)
* [Entidad `BiometricLine`](../diataxis/models/entity_biometricline.md)
* [Entidad `SpeciesParameter`](../diataxis/models/entity_speciesparameter.md)
* [Entidad `CapturePoint`](../diataxis/models/entity_capturepoint.md)
* [Entidad `SampleTrackingPoint`](../diataxis/models/entity_sampletrackingpoint.md)

---

## 🔗 Enlaces Cruzados con otros MOCs
* [MOC Móvil y Offline-First](moc_mobile_offline.md): Captura de datos biométricos en alta mar sin conectividad.
* [MOC Operaciones y Soporte](moc_operaciones_infraestructura.md): Registro de actividades de campo institucionales.
* [Reglas de Negocio Globales](../business_rules.md)
* [Catálogo Principal](../index.md)
