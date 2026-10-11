# Análisis Técnico y Arquitectónico: Módulo REDINPESCA (`cenipa_redinpesca`)

## 1. Visión General y Propósito del Sistema

El ecosistema **REDINPESCA** (Red Nacional de Investigadores de Pesca y Acuicultura) es el subsistema de CENIPA encargado del **perfilamiento, acreditación curricular, caracterización productiva y geolocalización** de los actores del sector pesquero y acuícola venezolano:
- **Investigadores e Innovadores:** Perfiles científicos con trayectoria académica, publicaciones (DOI) y proyectos.
- **Pescadores y Acuicultores:** Productores primarios, caracterización de artes de pesca, embarcaciones e infraestructura acuícola.
- **Instituciones y Universidades:** Centros de investigación, laboratorios y casas de estudio vinculadas.
- **Comunidades y CONPPAs:** Consejos del Poder Popular de Pescadores y Pescadoras, Acuicultores y Acuicultoras y sus comunidades pesqueras oficiales georreferenciadas.

---

## 2. Arquitectura de Módulos y Dependencias (Patrón Glue Module)

Para evitar dependencias monolíticas circulares, la arquitectura está dividida en un módulo núcleo y dos módulos satélites / puente:

```mermaid
graph TD
    subgraph Core Odoo
        BASE[base / contacts / website / portal / mail]
        LOC[l10n_ve_location]
    end

    subgraph Modulo Nucleo
        RED[cenipa_redinpesca<br/>Version 1.3<br/>Perfiles, CV, Caracterizacion, Snippets Mapas]
    end

    subgraph Ecosistema de Operaciones y Servicios
        ACT[cenipa_actividades<br/>Planificacion y Asistencia QR en Campo]
        SIR[cenipa_siren_api<br/>Integracion con Sistema SIRENA]
    end

    subgraph Modulos Puente Auto-instalables
        GLUE_ACT[cenipa_actividades_redinpesca<br/>auto_install: True]
        GLUE_SIR[cenipa_redinpesca_sirena<br/>auto_install: True]
    end

    RED --> BASE
    RED --> LOC
    GLUE_ACT -.->|depends| ACT
    GLUE_ACT -.->|depends| RED
    GLUE_SIR -.->|depends| RED
    GLUE_SIR -.->|depends| SIR
```

### Detalle de Componentes:
1. **`cenipa_redinpesca` (Core):**
   - Extiende `res.partner` para incorporar tipología de perfil, esquema SAIME/ReCITVEN de 4 nombres y cédula/RIF venezolano.
   - Gestiona el currículum vitae relacional (6 modelos de formación, reconocimientos y experiencia).
   - Motor dinámico EAV para caracterización productiva.
   - Portal web `/my/cenipa/profile` y registro público `/registro-cenipa`.
   - Snippet público de directorio y mapa interactivo Leaflet + ArcGIS Imagery.
2. **`cenipa_actividades_redinpesca` (Puente Actividades):**
   - Desacoplado con `auto_install: True`.
   - Extiende `cenipa.actividad.participante` agregando campos `related` hacia `partner_id.cenipa_job_position_id`, `cenipa_profile_type_id` y `cenipa_verified`.
3. **`cenipa_redinpesca_sirena` (Puente SIRENA):**
   - Sincroniza CONPPAs y Comunidades Pesqueras desde el sistema SIRENA.
   - Enlaza geometrías GeoJSON oficiales con tolerancias WGS84 para Venezuela (0° a 16° N, -74° a -59° W).
   - Protege los registros importados declarándolos de solo lectura (`cenipa_is_from_sirena = True`).

---

## 3. Esquema de Modelos ORM (Python)

### 3.1. Extensión del Modelo Central `res.partner`
El modelo de contactos nativo de Odoo se convierte en la entidad canónica de la red:

| Campo ORM | Tipo | Atributos Clave | Propósito / Regla de Negocio |
|---|---|---|---|
| `cenipa_profile_type_id` | `Many2one` | `'cenipa.profile.type'`, index=True | Tipo de actor en la red (investigador, pescador, institución, conppa, etc.). |
| `cenipa_profile_type` | `Char` | `related='cenipa_profile_type_id.code'`, store=True | Código corto indexado para búsquedas y vistas condicionales. |
| `cenipa_first_name` | `Char` | Requerido si no es compañía | Primer nombre (Estructura SAIME / ReCITVEN). |
| `cenipa_middle_name` | `Char` | Opcional | Segundo nombre. |
| `cenipa_last_name` | `Char` | Requerido si no es compañía | Primer apellido. |
| `cenipa_second_last_name` | `Char` | Opcional | Segundo apellido. |
| `name` | `Char` | `compute='_compute_name'`, store=True | Nombre completo calculado automáticamente para personas físicas. |
| `vat_letter` | `Selection` | `['V', 'E', 'J', 'G', 'C', 'P']` | Letra fiscal venezolana (V: Venezolano, E: Extranjero, J: Jurídico, G: Gubernamental, C: Comunal, P: Pasaporte). |
| `vat_number` | `Char` | Numérico (sin puntos/guiones) | Número de documento fiscal / cédula. |
| `vat` | `Char` | `compute='_compute_vat'`, store=True | Identificador fiscal unificado (ej. `V12345678`). Validado por regex `^(V\|E\|J\|G\|C)\d{5,10}$`. |
| `cenipa_verified` | `Boolean` | default=False | Estado de verificación oficial de la identidad por el equipo CENIPA. |
| `cenipa_verification_token` | `Char` | copy=False | Token UUID generado para confirmación por correo electrónico. |
| `cenipa_institution_id` | `Many2one` | `'res.partner'` | Institución o universidad a la que pertenece el investigador/servidor. |
| `cenipa_conppa_id` | `Many2one` | `'res.partner'` | CONPPA al que está adscrito el pescador o acuicultor. |
| `cenipa_comunidad_pesquera_id`| `Many2one` | `'cenipa.comunidad.pesquera'` | Comunidad pesquera georreferenciada oficial. |
| `cenipa_latitude` / `longitude` | `Float` | digits=(10, 7) | Coordenadas WGS84 para el directorio y mapa interactivo. |
| `cenipa_documents_complete` | `Boolean` | compute, store=True | Indica si el usuario cargó y tiene aprobados todos los documentos exigidos para su perfil. |
| `cenipa_profile_complete` | `Boolean` | compute, store=True | `basic_info and cenipa_verified and cenipa_documents_complete`. |

### 3.2. Modelos Relacionales del Currículum Vitae (`curriculum_models.py`)

```mermaid
erDiagram
    res_partner ||--o{ cenipa_professional_instruction : "posee"
    res_partner ||--o{ cenipa_complementary_training : "asiste a"
    res_partner ||--o{ cenipa_recognition : "recibe"
    res_partner ||--o{ cenipa_work_experience : "labora en"
    res_partner ||--o{ cenipa_publication : "publica"
    res_partner ||--o{ cenipa_link : "enlaza"
    res_partner ||--o{ cenipa_characterization_value : "declara"
    res_partner ||--o{ cenipa_partner_document : "consigna"

    cenipa_professional_instruction {
        many2one university_id
        selection degree_level
        many2one obtained_degree_id
        string title
        date date_start
        date date_end
    }

    cenipa_publication {
        string title
        text summary
        string doi_number
        string research_line_name
    }

    cenipa_partner_document {
        many2one document_type_id
        many2one attachment_id
        selection state
        text rejection_reason
    }
```

- **`cenipa.professional.instruction`:** Instrucción universitaria (`degree_level`: bachiller, tsu, licenciado, ingeniero, especialista, magister, doctor, postdoctor).
- **`cenipa.complementary.training`:** Congresos, foros, cumbres (roles: asistente, ponente, organizador, oyente).
- **`cenipa.recognition`:** Premios y reconocimientos institucionales.
- **`cenipa.work.experience`:** Trayectoria profesional y cargos desempeñados.
- **`cenipa.publication`:** Producción científica con DOI y línea de investigación.
- **`cenipa.link`:** Enlaces a Google Scholar, ResearchGate, ORCID, LinkedIn.

### 3.3. Motor EAV de Caracterización Productiva (`characterization_models.py`)
Permite al administrador definir parámetros dinámicos sin modificar código:
- **`cenipa.characterization.parameter`:**
  - `name`: Nombre de la variable / pregunta.
  - `field_type`: `text`, `number`, `boolean`, `selection`.
  - `selection_options`: Valores separados por coma para listas desplegables.
  - `profile_type_ids`: Filtro Many2many para qué perfiles aplica.
  - *Regla de integridad:* Prohibido `unlink()`; se fuerza el archivado (`active = False`) para salvaguardar el histórico.
- **`cenipa.characterization.value`:**
  - `partner_id`: Propietario.
  - `parameter_id`: Variable evaluada.
  - `value`: Valor almacenado en formato texto.
  - Restricción SQL: `unique(partner_id, parameter_id)`.

### 3.4. Auditoría y Aprobación Documental (`cenipa_partner_document.py`)
- **`cenipa.document.type`:** Configuración de requisitos por perfil (Cédula, RIF, Título, Acta Constitutiva, CV, Foto). Límites de peso (`max_file_size_mb`) y tipos MIME permitidos.
- **`cenipa.partner.document`:** Registro de cada documento con flujo de estados:
  - `pending` -> `action_approve()` (Envía correo con plantilla `mail_template_cenipa_document_approved`).
  - `pending` -> `action_reject()` (Exige `rejection_reason` y envía `mail_template_cenipa_document_rejected`).

---

## 4. Flujos Funcionales y Controladores Web

### 4.1. Flujo de Registro Público y Verificación de Cuentas (`controllers/registration.py`)

```mermaid
sequenceDiagram
    autonumber
    actor U as Usuario (Público)
    participant C as CenipaRegistration Controller
    participant DB as Base de Datos (ORM)
    participant M as Mail Server

    U->>C: GET /registro-cenipa
    C-->>U: Formulario de Registro Dinámico
    U->>C: POST /registro-cenipa/submit (Datos + Password)
    C->>DB: Validar formato Cédula/RIF y unicidad
    C->>DB: Buscar coincidencia en res.partner o hr.employee
    alt Contacto ya tiene usuario activo
        C-->>U: Error: Cuenta existente, iniciar sesión
    else Contacto nuevo o existente sin usuario
        C->>DB: Crear/Actualizar res.partner (cenipa_verified=False)
        C->>DB: Almacenar cenipa_verification_token (UUID) y temp_password
        C->>M: Enviar correo de verificación con token
        C-->>U: Pantalla de Registro Exitoso (Revisar Correo)
    end

    U->>C: GET /registro-cenipa/verify?token=UUID
    C->>DB: Validar token y recuperar temp_password
    C->>DB: Crear res.users (group_portal) con temp_password
    C->>DB: Marcar cenipa_verified=True y limpiar temp_password
    C-->>U: Redirección / Confirmación de Cuenta Activada
```

### 4.2. Portal de Usuario (`controllers/portal.py`)
- **`/my/account`:** Interceptado para redirigir automáticamente a `/my/cenipa/profile`.
- **`/my/cenipa/profile`:** Panel central con navegación por pestañas:
  - *Datos Personales y Ubicación:* Selectores geográficos en cascada (`/my/cenipa/location/get_data`).
  - *Currículum:* Operaciones CRUD para títulos, empleos y publicaciones.
  - *Caracterización Productiva:* Preguntas dinámicas según el tipo de perfil.
  - *Documentación:* Carga multipart con validación estricta de extensiones y tamaños máximos.

### 4.3. Snippets Dinámicos y Mapa Leaflet (`controllers/main.py`)
- **`/snippet/cenipa/investigators`:** Directorio público paginado con filtros por nombre, estado, área de investigación y grado académico.
- **`/snippet/cenipa/map_data`:**
  - Devuelve los actores georreferenciados activos (`cenipa_verified = True`, `cenipa_is_public = True`).
  - **Filtro de contorno geográfico:** Descarta coordenadas fuera de los límites realistas de Venezuela (0.0° a 16.0° Lat N, -74.0° a -59.0° Lon W) para evitar distorsiones del mapa en navegadores.
  - **Frontend:** Consumido por `publicWidget.registry.CenipaInvestigatorsMap` en `static/src/js/map_snippet.js`, utilizando capas de mosaicos satelitales ArcGIS (`World_Imagery`), polígonos GeoJSON de fronteras venezolanas y agrupación con `Leaflet.markercluster`.

---

## 5. Matriz de Seguridad y Control de Acceso

1. **Categoría y Grupos:**
   - Categoría: `CENIPA Redinpesca`.
   - Grupo Interno: `cenipa_redinpesca.group_cenipa_contacts_viewer` (hereda de `base.group_user`, asignado a administradores para visualizar el menú raíz de Contactos).
2. **Reglas de Registro (Record Rules - Multi-Tenant Portal):**
   - Todo registro documental (`cenipa.partner.document`) y elemento curricular (`cenipa.professional.instruction`, `cenipa.work.experience`, `cenipa.publication`, etc.) posee una regla estricta para `base.group_portal`:
     ```xml
     <field name="domain_force">[('partner_id', '=', user.partner_id.id)]</field>
     ```
   - Evita la fuga de datos curriculares entre usuarios externos del portal.
3. **Inmutabilidad de Datos SIRENA:**
   - En `models/res_partner.py` (módulo `cenipa_redinpesca_sirena`):
     ```python
     if not self.env.context.get('sirena_sync'):
         for record in self:
             if record.cenipa_is_from_sirena:
                 raise UserError("Este perfil fue importado desde Sirena y es de solo lectura.")
     ```

---

## 6. Fortalezas, Puntos Críticos y Recomendaciones de Evolución

### Fortalezas Destacadas
- **Desacoplamiento Limpio:** Uso del patrón *Glue Module* (`cenipa_actividades_redinpesca` y `cenipa_redinpesca_sirena`) con `auto_install: True`, evitando dependencias cruzadas duras.
- **Normalización de Identidad Venezolana:** Separación de los 4 nombres conforme a estándares SAIME y validación rigurosa de prefijos RIF/Cédula.
- **Resiliencia Geoespacial:** Filtrado de coordenadas erróneas (0, 0 o fuera de Venezuela) para garantizar estabilidad del visualizador Leaflet.

### Puntos Críticos Identificados y Mitigaciones
1. **Contraseña Temporal en Texto Plano en Registro (`cenipa_temp_password`):**
   - *Riesgo:* Se almacena transitoriamente en `res.partner` mientras el usuario valida el correo.
   - *Mitigación existente:* Solo visible para `base.group_erp_manager` y se borra inmediatamente al confirmar (`cenipa_temp_password = False`).
   - *Recomendación:* Migrar a un hash temporal o enlace directo `auth_signup` con token criptográfico firmado.
2. **Compatibilidad con `cenipa_actividades`:**
   - Si se instalan ambos módulos en una base de datos nueva, verificar que `cenipa_actividades_redinpesca` se actualice en conjunto para desplegar las columnas extendidas en las minutas de actividades.

---

## 🔗 Enlaces Cruzados de Arquitectura
- [Índice Maestro del Wiki](index.md)
- [Arquitectura del Sistema](architecture.md)
- [Reglas de Negocio](business_rules.md)
- [Módulo Custom Quiz eLearning](diataxis/modules/module_custom_quiz_elearning.md)
- [Módulo Web Drivers](diataxis/modules/module_web_drivers.md)
