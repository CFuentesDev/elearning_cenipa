# Arquitectura de Onboarding Rápido y Gatekeeper de Ficha del Estudiante (CENIPA)

## 1. Visión y Propósito
El sistema de educación a distancia de CENIPA (`plataformaeducativa.cenipa.gob.ve`) cuenta con una base de usuarios amplia de servidores públicos, pescadores, acuicultores y profesionales del sector pesquero.

Para minimizar la fricción en el registro y al mismo tiempo garantizar la recopilación integral de datos requeridos para la emisión de certificados oficiales, se implementa una arquitectura desacoplada en dos fases:
1. **Fase 1 - Registro Rápido (Quick Signup):** El usuario se crea exclusivamente con Nombres y Apellidos, Cédula de Identidad (V/E/J/RIF), Correo Electrónico y Contraseña.
2. **Fase 2 - Gatekeeper de Contenidos y Ficha Integral:** El usuario puede explorar e inscribirse libremente en cursos. Sin embargo, no puede comenzar lecciones (`slide.slide`), reproducir video ni presentar quizzes evaluables hasta completar la Ficha del Estudiante en `/my/student/profile`.

---

## 2. Diagrama de Flujo del Onboarding

```mermaid
flowchart TD
    A[Visitante Anónimo] -->|Accede a /web/signup| B[Formulario de Registro Rápido]
    B -->|Envía Nombre, Cédula, Correo, Clave| C[Creación de res.users y res.partner]
    C -->|Login Automático| D[Catálogo de Cursos /slides]
    D -->|Selecciona Curso| E[Página de Curso /slides/id]
    E -->|Clic en Unirse al Curso| F[slide.channel.partner Creado]
    F -->|Inscrito con Éxito| G{¿Ficha de Estudiante Completa?}
    G -->|Sí| H[Acceso Libre a Lecciones y Evaluaciones]
    G -->|No| I[Aviso Ficha Pendiente en Sidebar]
    I -->|Clic en Comenzar Lección| J[Gatekeeper Intercepta slide_view]
    J -->|Redirige a| K[/my/student/profile?gate=1&redirect=url]
    K -->|Llena Datos Obligatorios y Guarda| L[is_student_profile_completed = True]
    L -->|Retorno Fluido al URL Original| H
```

---

## 3. Modelo de Datos y Validación

### Campo `is_student_profile_completed` (`res.partner`)
Campo booleano computado y almacenado (`store=True, index=True`).

#### Criterio de Completitud:
- **Identidad:** `(cenipa_first_name and cenipa_last_name) or name`
- **Cédula:** `cenipa_id_card or vat`
- **Nacimiento:** `cenipa_birthdate or (user_id and user_id.custom_dob)`
- **Sexo:** `cenipa_gender or (user_id and user_id.custom_sex)`
- **Teléfono:** `phone or mobile`
- **Ubicación Geográfica:** `state_id`, `user_municipality_id` y `user_parish_id` (o sus equivalentes en `user_id`)
- **Institucional:** `cenipa_ente_adscripcion` (o selección de ente en usuario/partner)
- **Nivel de Instrucción:** `cenipa_academic_level` (o selección educativa en usuario/partner)
- **Emergencia:** `emergency_contact_name` y `emergency_contact_phone`

---

## 4. Controladores Involucrados

| Controlador | Método | Acción |
| :--- | :--- | :--- |
| `AuthSignupHomeVat` | `web_auth_signup` | Procesa el registro con validación de cédula única y delega en `_signup_create_user`. |
| `ResUsers` | `_signup_create_user` | Crea el usuario e inicializa en `partner_id` los campos `vat`, `cenipa_id_card`, `cenipa_id_card_prefix`, `cenipa_first_name` y `cenipa_last_name`. |
| `WebsiteSlidesCustom` | `slide_view` | Gatekeeper: si el estudiante no tiene `is_student_profile_completed`, redirige a `/my/student/profile?gate=1&redirect=<url>`. |
| `WebsiteSlidesCustom` | `slide_quiz_submit` | Rechaza la presentación de intentos de evaluación si la ficha está incompleta. |
| `WebsiteSlidesCustom` | `track_video_time` | Bloquea el registro de interacción si la ficha está incompleta. |
| `CenipaStudentPortal` | `portal_my_student_profile` | Recibe `gate=1` y despliega la alerta visual contextual indicando los campos obligatorios (*). |
| `CenipaStudentPortal` | `portal_update_student_profile` | Guarda la información y, si `is_student_profile_completed` es True y se proporcionó `redirect`, retorna automáticamente a la lección. |

---

## 🔗 Enlaces Cruzados
- [Índice del Wiki](../index.md)
- [Arquitectura del Sistema](../architecture.md)
- [Reglas de Negocio](../business_rules.md)
- [Módulo Custom Quiz eLearning](modules/module_custom_quiz_elearning.md)
- [Módulo Web Drivers](modules/module_web_drivers.md)
- [Análisis REDINPESCA](../analisis_modulo_redinpesca.md)
