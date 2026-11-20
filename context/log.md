# Context Log — CENIPA Campus Universitario (Odoo 18)

## [2026-11-19] Inicialización de Rama `v18/develop` y Fase 1 (`cenipa_academic_core`)
* Creada rama huérfana `v18/develop` vía `git worktree` en `cenipa-v18` sin afectar la instancia Odoo 15 (`develop`).
* Configurada infraestructura Docker aislada (`odoo:18.0`, `postgres:17.4`, `nginx:1.28-alpine`) con:
  * Restricción administrativa `/web` y `/web/session/authenticate` mediante `$cenipa_admin_network` real.
  * Rate limiting calibrado (`300r/m`, `burst=100 nodelay`) en rutas de autenticación.
  * PostgreSQL aislado en red interna Docker sin puerto expuesto en el host, y volúmenes nombrados.
* Implementado el módulo **Fase 1: `cenipa_academic_core`**:
  * Modelos institucionales: `academic.campus`, `academic.faculty`, `academic.modality`, `academic.level`, `academic.grading.scale`.
  * Modelos curriculares: `academic.subject`, `academic.subject.equivalence`, `academic.program`, `academic.curriculum`, `academic.curriculum.line`.
  * Servicio puro desacoplado `services/curriculum_validator.py` para detección de ciclos en grafos de prelaciones, validación de tramos y verificación de elegibilidad de materias.
  * Datos semilla venezolanos (modalidades, niveles académicos y escala `0–20`) y suite de pruebas unitarias (`tests/test_curriculum_validator.py`) + pruebas ORM Odoo (`addons/cenipa_academic_core/tests/test_academic_core.py`).


## [2026-11-19] Inyección de reglas y skill de verificación en .agents + guardrails automáticos
* Adaptado .agents/AGENTS.md y reglas SDD/Wiki a Odoo 18 Campus (v18/develop), eliminando reglas ajenas de Flutter y cenipa_actividades; creada .agents/rules/campus-engineering-guardrails.md y skill cenipa-campus-verify; agregado context/engineering_rules.md y tests/test_architecture_guardrails.py.
