# Arquitectura del Sistema — CENIPA Campus Universitario (Odoo 18)

## Diagrama de Entidad-Relación (Fase 1: `cenipa_academic_core`)

```mermaid
erDiagram
    ACADEMIC_CAMPUS ||--o{ ACADEMIC_FACULTY : "aloja"
    ACADEMIC_FACULTY ||--o{ ACADEMIC_PROGRAM : "coordina"
    ACADEMIC_FACULTY ||--o{ ACADEMIC_SUBJECT : "administra"
    ACADEMIC_LEVEL ||--o{ ACADEMIC_PROGRAM : "clasifica"
    ACADEMIC_GRADING_SCALE ||--o{ ACADEMIC_PROGRAM : "evalua"
    ACADEMIC_PROGRAM ||--o{ ACADEMIC_CURRICULUM : "versiona"
    ACADEMIC_CURRICULUM ||--o{ ACADEMIC_CURRICULUM_LINE : "contiene"
    ACADEMIC_SUBJECT ||--o{ ACADEMIC_CURRICULUM_LINE : "integra"
    ACADEMIC_CURRICULUM_LINE }o--o{ ACADEMIC_CURRICULUM_LINE : "prerrequisitos / correquisitos"
    ACADEMIC_SUBJECT ||--o{ ACADEMIC_SUBJECT_EQUIVALENCE : "equivale_a"
```

## Capas por Módulo

```text
cenipa_academic_core/
├── models/       # Persistencia ORM, constrains SQL/Python y cómputos almacenados
├── services/     # Lógica pura desacoplada del ORM (grafos de prelación, validadores)
├── security/     # Grupos de Campus Universitario e ir.model.access.csv
├── data/         # Catálogos base (modalidades, niveles, escala 0-20)
├── views/        # Vistas backend (form, list, search) y menús
└── tests/        # Pruebas TransactionCase de Odoo
```

## Roadmap Modular Completo (Fases 1–7)

```mermaid
flowchart LR
    F1["Fase 1: cenipa_academic_core<br/>(Catálogo, Pensum, Prelaciones)"]
    F2["Fase 2: cenipa_academic_offer<br/>(Períodos, Ventanas, Secciones)"]
    F3["Fase 3: cenipa_admission<br/>(Admisión, Matrícula, Recaudos)"]
    F4["Fase 4: cenipa_enrollment<br/>(Inscripción, Cupos, Choques)"]
    F5["Fase 5: cenipa_grading<br/>(LMS, Asistencia, Gradebook)"]
    F6["Fase 6: cenipa_control_estudios<br/>(Actas, Rectificación, Kardex)"]
    F7["Fase 7: cenipa_graduation<br/>(Egreso, Constancias, QR)"]
    F1 --> F2 --> F3 --> F4 --> F5 --> F6 --> F7
```

---
Ver también: [Índice Principal](index.md) · [Reglas de Negocio](business_rules.md) · [Reglas de Ingeniería](engineering_rules.md)

