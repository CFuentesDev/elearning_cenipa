# Reglas de Negocio Académicas — Campus CENIPA (Odoo 18)

## 1. Estructura Institucional y Catálogo
1. **Separación SIS / LMS:** Las carreras, materias, períodos y secciones pertenecen al núcleo SIS (`cenipa_academic_*`). `website_slides` actúa únicamente como aula virtual vinculada a una sección ofertada.
2. **Niveles y Escalas:**
   * Escala institucional estándar: **0.00 a 20.00 puntos**.
   * Nota mínima aprobatoria por defecto: **10.00** (Pregrado / Diplomados / Extensión) y **14.00** (Especialización / Maestría / Doctorado), configurable por `academic.program` y `academic.grading.scale`.
3. **Unidades Curriculares (Materias):**
   * Toda materia posee un código único (`code`), Unidades Crédito (`credits >= 0`), horas teóricas/prácticas y clasificación (`mandatory`, `elective`, `practice`, `thesis`).
   * Las materias pueden declararse equivalentes (`academic.subject.equivalence`) globalmente o acotadas a un programa, en modo unidireccional o bidireccional.

## 2. Pensum y Prelaciones
1. **Versionado de Pensum:** Un `academic.program` puede tener múltiples versiones de `academic.curriculum` (`draft`, `active`, `archived`). Un estudiante queda adscrito a la versión vigente al momento de su matrícula.
2. **Integridad de Prelaciones (`services/curriculum_validator.py`):**
   * Una línea de pensum no puede prelarse a sí misma ni formar ciclos (ej. A → B → A).
   * Un **prerrequisito** estricto debe pertenecer a un tramo/semestre anterior al de la materia dependiente (`term_number` menor).
   * Un **correquisito** puede cursarse simultáneamente en el mismo tramo o haber sido aprobado previamente.
   * Las prelaciones dentro de un pensum solo pueden referenciar líneas del mismo `academic.curriculum`.

## 3. Principios de Ingeniería del Código
1. **Capa de Servicios (`services/`):** Las validaciones algorítmicas puras (detección de ciclos en grafos de prelaciones, evaluación de elegibilidad de inscripción, cálculo de índices) se implementan como funciones/clases Python puras desacopladas del ORM para permitir pruebas unitarias rápidas.
2. **Controladores finos y RBAC explícito:** Prohibido resolver reglas de negocio o escrituras masivas con `.sudo()` en controladores HTTP. Los permisos se gobiernan mediante grupos e `ir.rule` en `security/`.
3. **Seguridad de entorno:** Sin credenciales en código ni puertos de PostgreSQL expuestos en el host.

---
Ver también: [Índice Principal](index.md) · [Arquitectura](architecture.md) · [Reglas de Ingeniería](engineering_rules.md)
