---
title: "MOC: Gestión Pública ERP, Migración SIGESP y Nómina ONAPRE"
type: explanation
domain: sigesp
date: 2026-09-21
status: active
tags: [moc, sigesp, odoo, erp, nomina, onapre, presupuesto, contabilidad]
---

# 💼 Mapa de Contenido: Gestión Pública ERP, SIGESP y Nómina ONAPRE

> **Pórtico Temático:** Centraliza la arquitectura de migración desde SIGESP v4.1 hacia Odoo 18, deconstrucción presupuestaria, nómina ONAPRE, archivos de pago bancario BDV y auditorías salariales.

---

## 🏛️ 1. Diagnóstico y Migración SIGESP ➜ Odoo 18
* [Decisión Estratégica: SIGESP vs Odoo Localización](../decision_sigesp_vs_odoo_localizacion.md)
* [Análisis Técnico de SIGESP v4.1](../analyses_sigesp/analisis_sigesp_v4_1.md)
* [Mapeo de Brechas SIGESP vs CENIPA ERP](../mapeo_brechas_sigesp_vs_cenipa_erp.md)
* [Mapeo Detallado SIGESP - CENIPA](../analyses_sigesp/mapeo_detallado_sigesp_cenipa.md)
* [Documentación General de Localización](../analyses_sigesp/DOCUMENTACION_LOCALIZACION_CENIPA.md)
* [MVP CENIPA ERP](../analyses_sigesp/mvp_cenipa_erp.md)
* [Catálogo de Módulos y Funciones SIGESP](../analyses_sigesp/sigesp_modulos_funciones.md)

---

## 📊 2. Brechas Funcionales por Fase
* [Brechas Fase 1: Presupuesto (SPG/SPI)](../analyses_sigesp/brechas_fase1_presupuesto.md)
* [Brechas Fase 2: Contabilidad y Bancos (SCG/SCB)](../analyses_sigesp/brechas_fase2_contabilidad_bancos.md)
* [Brechas Fase 3: Compras y Logística (SOC/SEP/SIV)](../analyses_sigesp/brechas_fase3_logistica.md)
* [Brechas Fase 4: Módulos Ausentes y Faltantes](../analyses_sigesp/brechas_fase4_ausentes.md)

---

## 💵 3. Nómina ONAPRE, Tabuladores y Auditorías Salariales
* [Reglas Salariales y Tabuladores ONAPRE](../reglas_salariales_onapre_cenipa.md)
* [Relación ONAPRE: Partidas, Conceptos y Contabilidad](../relacion_onapre_partidas_conceptos_nomina_contabilidad.md)
* [Análisis de Recibo de Pago Modelo](../analisis_recibo_de_pago_modelo_cenipa.md)
* [Resumen Analítico en Procesamiento de Nóminas](../resumen_analitico_procesamiento_nominas_cenipa.md)
* [Análisis de Redundancia: Empleado vs Contrato](../analisis_redundancia_campos_empleado_contrato.md)
* [Auditoría Antigüedad Total y Seguro Social (SSO)](../auditoria_antiguedad_total_sso_todos_empleados.md)
* [Análisis de Nómina 1era Quincena Enero 2026](../analisis_nomina_cenipa_1era_quincena_enero_2026.md)
* [Auditoría Bono Vacacional (Nómina 17 Calidad)](../auditoria_bono_vacacional_nomina_17_calidad.md)
* [Informe de Discrepancias Bono Vacacional (24 Casos)](../informe_discrepancias_bono_vacacional_24_trabajadores.md)
* [Ejecución Bono Vacacional Septiembre 2026](../ejecucion_nomina_bono_vacacional_septiembre_2026.md)
* [Ejecución Histórica Cestaticket 2026](../ejecucion_historica_cestaticket_2026.md)

---

## 🗄️ 4. Módulos Odoo Correspondientes (Presupuesto Público, Nómina y Bienes Nacionales)
* [Módulo Odoo: `cenipa_payroll`](../diataxis/modules/module_cenipa_payroll.md)
* [Módulo Odoo: `payroll`](../diataxis/modules/module_payroll.md)
* [Módulo Odoo: `account_budget_oca`](../diataxis/modules/module_account_budget_oca.md)
* [Módulo Odoo: `l10n_ve_public_budget_base`](../diataxis/modules/module_l10n_ve_public_budget_base.md)
* [Módulo Odoo: `l10n_ve_public_budget_accounting`](../diataxis/modules/module_l10n_ve_public_budget_accounting.md)
* [Módulo Odoo: `l10n_ve_public_budget_purchase`](../diataxis/modules/module_l10n_ve_public_budget_purchase.md)
* [Módulo Odoo: `l10n_ve_public_budget_payroll`](../diataxis/modules/module_l10n_ve_public_budget_payroll.md)
* [Módulo Odoo: `l10n_ve_public_sudebip`](../diataxis/modules/module_l10n_ve_public_sudebip.md)
* [Módulo Odoo: `conati_inventory`](../diataxis/modules/module_conati_inventory.md)
* [Módulo Odoo: `pluggin_attendance_cenipa`](../diataxis/modules/module_pluggin_attendance_cenipa.md)

---

## 🔗 Enlaces Cruzados con otros MOCs
* [MOC Operaciones e Infraestructura](moc_operaciones_infraestructura.md): Servidores, base de datos Postgres y seguridad.
* [Reglas de Negocio Globales](../business_rules.md)
* [Catálogo Principal](../index.md)
