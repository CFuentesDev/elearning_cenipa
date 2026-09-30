# Plan de Implementación (SDD) - Onboarding Rápido y Gatekeeper de Ficha del Estudiante (CENIPA)

## 1. Visión General y Objetivos
Actualmente, el proceso de registro en `plataformaeducativa.cenipa.gob.ve` exige llenar más de 15 campos obligatorios (ubicación completa, nivel educativo, estatus laboral, ente de adscripción, fecha de nacimiento, sexo, teléfono, etc.) en `/web/signup`, generando alta fricción y abandono de usuarios.

Inspirado en el patrón de onboarding modular de **REDINPESCA**:
1. **Registro Rápido (Quick Signup):** Reducir el formulario de registro en `/web/signup` a los datos esenciales: **Nombre completo**, **Cédula de Identidad (Tipo + Número)**, **Correo Electrónico (Login)** y **Contraseña**.
2. **Inscripción Libre a Cursos:** El usuario registrado puede ingresar de inmediato a la plataforma educativa, explorar el catálogo y unirse a los cursos (`slide.channel`).
3. **Gatekeeper de Ficha Obligatoria:** Si el usuario intenta comenzar o visualizar cualquier lección (`slide.slide`), reproducir video o presentar evaluaciones sin haber completado la Ficha de Campos del Estudiante, el sistema intercepta la petición y lo redirige de forma amigable a `/my/student/profile?gate=1&redirect=<url>`, retornándolo automáticamente al curso tan pronto complete y guarde su ficha.

---

## 2. Modelos de Datos y Lógica de Negocio

### A. Módulo `custom_quiz_elearning` (`models/res_partner.py`)
- **Nuevo campo computado y almacenado:**
  ```python
  is_student_profile_completed = fields.Boolean(
      string='Ficha de Estudiante Completada',
      compute='_compute_is_student_profile_completed',
      store=True,
      index=True,
      help='Indica si el estudiante ha completado todos los campos obligatorios requeridos para cursar y certificarse.'
  )
  ```
- **Lógica de cómputo `_compute_is_student_profile_completed`:**
  Un perfil se considera completado si cuenta con los siguientes campos válidos y no vacíos:
  1. **Identidad:** `(cenipa_first_name and cenipa_last_name) or name`
  2. **Cédula:** `cenipa_id_card or vat`
  3. **Fecha de Nacimiento:** `cenipa_birthdate or (user_id and user_id.custom_dob)`
  4. **Sexo:** `cenipa_gender or (user_id and user_id.custom_sex)`
  5. **Teléfono:** `phone or mobile`
  6. **Estado (Geográfico):** `state_id or (user_id and user_id.custom_state_id)`
  7. **Municipio:** `user_municipality_id or (user_id and user_id.custom_municipality_id)`
  8. **Parroquia:** `user_parish_id or (user_id and user_id.custom_parish_id)`
  9. **Ente de Adscripción:** `cenipa_ente_adscripcion or user_entity_sel or (user_id and user_id.entity_sel)`
  10. **Nivel Educativo:** `cenipa_academic_level or (user_id and user_id.edu_sel)`
  11. **Contacto de Emergencia:** `emergency_contact_name and emergency_contact_phone`

### B. Módulo `web_drivers` (`models/models.py`)
- En `_signup_create_user(self, values)`:
  - Cuando se crea el usuario desde el registro web con `doc_type` y `vat`:
    - Propagar a `partner_id`: `cenipa_id_card = values['vat']`, `cenipa_id_card_prefix = values.get('doc_type', 'V')`.
    - Si `name` contiene nombres y apellidos separados por espacio, autocompletar preliminarmente `cenipa_first_name` y `cenipa_last_name` en `partner_id`.
    - No exigir campos secundarios en el registro.

---

## 3. Especificación de Endpoints y Vistas

### A. Vista QWeb de Registro (`web_drivers/views/views_extensions.xml`)
- Modificar el template `auth_signup_fields_override`:
  - Conservar únicamente:
    1. `field-login` (Correo Electrónico)
    2. `field-name` (Nombres y Apellidos)
    3. `field-vat` (Cédula: `doc_type` + `vat`)
    4. `field-password` (Contraseña)
    5. `field-confirm_password` (Confirmar Contraseña)
  - Remover del formulario los bloques de selección geográfica (`custom_country_id`, `custom_state_id`, `custom_municipality_id`, `custom_parish_id`), `custom_ethnic_group_id`, `custom_dob`, `custom_sex`, `phone`, `edu_sel`, `work_state`, `ocupation_sel`, `entity_sel` y los scripts JavaScript en cascada.

### B. Controlador de Registro (`web_drivers/controllers/controllers.py`)
- En `AuthSignupHomeVat.web_auth_signup`:
  - Validar duplicados de `vat` únicamente si viene en el POST.
  - No requerir `phone` ni otros campos opcionales en el paso de registro inicial.
  - Asegurar compatibilidad para que el flujo de Odoo complete el login automático tras el registro.

### C. Gatekeeper de Cursos y Lecciones (`custom_quiz_elearning/controllers/main.py`)
- En `WebsiteSlidesCustom.slide_view(self, slide, **kwargs)`:
  - Verificar si el usuario está autenticado y no es público (`not request.env.user._is_public()`).
  - Evaluar `request.env.user.partner_id.is_student_profile_completed`:
    - Si es `False`:
      - Capturar la URL actual (`request.httprequest.full_path`).
      - Redirigir a `/my/student/profile?gate=1&redirect=` + `werkzeug.urls.url_quote(full_path)`.
- En `slide_quiz_submit`:
  - Si el usuario no tiene la ficha completa: rechazar con mensaje de error explicativo.
- En `track_video_time`:
  - Si el usuario no tiene la ficha completa: bloquear tracking.

### D. Aviso Informativo en la Vista del Curso (`custom_quiz_elearning/views/website_slides_templates.xml`)
- En `custom_course_sidebar`:
  - Si el usuario está inscrito (`channel.is_member`) pero su ficha está incompleta (`not env.user.partner_id.is_student_profile_completed`):
    - Mostrar tarjeta/banner de advertencia amigable:
      *"¡Estás inscrito en este curso! Para acceder a las lecciones y presentar evaluaciones, completa tu Ficha de Estudiante."*
    - Botón de acción: *"Completar Ficha de Estudiante"* apuntando a `/my/student/profile?gate=1&redirect=/slides/#{channel.id}`.

### E. Ficha del Estudiante (`custom_quiz_elearning/controllers/portal_student.py` y `portal_student_templates.xml`)
- En `models/res_partner.py`:
  - Implementar el método helper `get_missing_student_profile_fields(self)`:
    - Retorna una lista ordenada con las etiquetas amigables de los campos que faltan por completar:
      1. Nombres y Apellidos
      2. Cédula de Identidad
      3. Fecha de Nacimiento
      4. Sexo
      5. Teléfono Principal
      6. Estado / Región
      7. Municipio
      8. Parroquia
      9. Ente de Adscripción
      10. Nivel de Instrucción
      11. Contacto de Emergencia
    - Garantizar paridad exacta 1:1 con la lógica de `_compute_is_student_profile_completed`.
- En `portal_my_student_profile`:
  - Recibir parámetros `gate` y `redirect`.
  - Pasar `is_gate=bool(kw.get('gate'))`, `redirect_url=kw.get('redirect')` y `missing_profile_fields=partner.get_missing_student_profile_fields()` al contexto QWeb.
- En `portal_student_templates.xml`:
  - Si `is_gate` o `not partner.is_student_profile_completed`:
    - Renderizar el banner destacado (`alert alert-warning`) de advertencia.
    - **Debajo del texto de la notificación**, mostrar un bloque distintivo con la lista de campos faltantes representados mediante badges / pills interactivos con iconos (`fa-clock-o` / `fa-exclamation-circle`), indicando exactamente qué datos debe completar el usuario.
    - Agregar campo `<input type="hidden" name="redirect" t-att-value="redirect_url"/>` dentro del formulario `form action="/my/student/update_profile"`.
- En `website_slides_templates.xml`:
  - En el sidebar del curso, mostrar de forma compacta los campos pendientes en el aviso de "Ficha de Estudiante pendiente".
- En `portal_update_student_profile`:
  - Procesar y guardar todos los datos recibidos.
  - Verificar si existe `post.get('redirect')` y si `partner.is_student_profile_completed`:
    - Redirigir al `post.get('redirect')` para que el estudiante retome inmediatamente su curso sin pasos extras.
    - Si no hay redirect, redirigir a `/my/student/profile?tab=personal&success_msg=1`.

---

## 4. Escenarios de Aceptación (Given - When - Then)

### Escenario 1: Registro Rápido
- **Given:** Un visitante anónimo en `/web/signup`.
- **When:** Ingresa únicamente Nombre, Cédula (V-12345678), Correo y Contraseña, y envía el formulario.
- **Then:** El sistema crea la cuenta exitosamente, inicia sesión automáticamente y lo lleva al catálogo de cursos sin exigir datos adicionales.

### Escenario 2: Inscripción Libre en Curso
- **Given:** Un usuario recién registrado con Ficha de Estudiante incompleta.
- **When:** Navega a un curso `/slides/curso-ejemplo` y presiona "Unirse al Curso".
- **Then:** El sistema procesa la inscripción, muestra el badge "Estás inscrito" y un aviso de "Ficha de Estudiante pendiente" con la lista de campos faltantes.

### Escenario 3: Bloqueo de Acceso a Lección (Gatekeeper) y Visualización de Campos Faltantes
- **Given:** Un usuario inscrito en un curso cuya ficha está incompleta.
- **When:** Intenta entrar a una lección `/slides/slide/leccion-1` o ingresa a `/my/student/profile`.
- **Then:** El sistema muestra la notificación "Ficha del Estudiante Requerida" e inmediatamente debajo renderiza las etiquetas de los campos pendientes específicos (ej. Fecha de Nacimiento, Sexo, Estado, Municipio, Parroquia, Ente, Contacto de Emergencia).

### Escenario 4: Completación de Ficha y Retorno Fluido
- **Given:** El usuario en `/my/student/profile?gate=1&redirect=/slides/slide/leccion-1`.
- **When:** Llena los campos faltantes señalados en la notificación y hace clic en "Guardar Información Personal".
- **Then:** El sistema guarda los datos, `is_student_profile_completed` se convierte en `True`, desaparece el aviso de campos pendientes, y el usuario es redirigido automáticamente a `/slides/slide/leccion-1` con la lección desbloqueada.

---

## 5. Plan de Ejecución Paso a Paso
1. **Paso 3.1:** Actualizar `addons/custom_quiz_elearning/models/res_partner.py` con el método `get_missing_student_profile_fields(self)` y sincronizar con `_compute_is_student_profile_completed`.
2. **Paso 3.2:** Actualizar `addons/custom_quiz_elearning/controllers/portal_student.py` para inyectar `missing_profile_fields` al contexto del portal.
3. **Paso 3.3:** Actualizar `addons/custom_quiz_elearning/views/portal_student_templates.xml` para renderizar los campos faltantes debajo de la notificación "Ficha del Estudiante Requerida".
4. **Paso 3.4:** Actualizar `addons/custom_quiz_elearning/views/website_slides_templates.xml` para incluir los campos faltantes en el sidebar del curso.
5. **Paso 3.5:** Validar compilación Python con `py_compile` y sintaxis XML.
6. **Paso 4:** Actualizar documentación en Wiki `/context` y registrar log atómico con `append_log.py`.

---

## 6. Aislamiento y Reglas de Seguridad Multi-Estado para Tutores y Proyectos (`slide.project`)

### A. Diagnóstico de la Problemática
Actualmente, los tutores regionales (`custom_quiz_elearning.group_gestion_participantes_tutor`) y coordinadores regionales (`group_gestion_participantes_regional`) pueden acceder a la lista general de proyectos (`slide.project`) en el backend de Odoo. Sin embargo, no existen registros `ir.rule` configurados para `slide.project` ni para `slide.project.deliverable` en `security/security.xml`. Como resultado, los tutores de un estado específico (ej. Sucre o Falcón) visualizan los proyectos de todos los estados del país sin restricción territorial.

### B. Especificación de Reglas de Seguridad (`ir.rule`)
1. **Regla `rule_slide_project_tutor` (`slide.project`):**
   - **Grupo:** `custom_quiz_elearning.group_gestion_participantes_tutor`
   - **Permisos:** Read=1, Write=1, Create=1, Unlink=0
   - **Dominio:**
     ```python
     ['|', '|',
      ('state_id', 'in', (user.custom_state_id | user.secondary_state_ids | user.tutor_state_ids).ids),
      ('leader_state_id', 'in', (user.custom_state_id | user.secondary_state_ids | user.tutor_state_ids).ids),
      ('tutor_ids', 'in', [user.id])]
     ```
2. **Regla `rule_slide_project_regional` (`slide.project`):**
   - **Grupo:** `custom_quiz_elearning.group_gestion_participantes_regional`
   - **Permisos:** Read=1, Write=1, Create=1, Unlink=0
   - **Dominio:**
     ```python
     ['|',
      ('state_id', 'in', (user.custom_state_id | user.secondary_state_ids | user.tutor_state_ids).ids),
      ('leader_state_id', 'in', (user.custom_state_id | user.secondary_state_ids | user.tutor_state_ids).ids)]
     ```
3. **Regla `rule_slide_project_admin` (`slide.project`):**
   - **Grupo:** `custom_quiz_elearning.group_gestion_participantes_admin`
   - **Permisos:** Read=1, Write=1, Create=1, Unlink=1
   - **Dominio:** `[(1, '=', 1)]`

4. **Reglas para Entregables (`slide.project.deliverable`):**
   - **Tutor:**
     ```python
     ['|', '|',
      ('project_id.state_id', 'in', (user.custom_state_id | user.secondary_state_ids | user.tutor_state_ids).ids),
      ('project_id.leader_state_id', 'in', (user.custom_state_id | user.secondary_state_ids | user.tutor_state_ids).ids),
      ('project_id.tutor_ids', 'in', [user.id])]
     ```
   - **Regional:**
     ```python
     ['|',
      ('project_id.state_id', 'in', (user.custom_state_id | user.secondary_state_ids | user.tutor_state_ids).ids),
      ('project_id.leader_state_id', 'in', (user.custom_state_id | user.secondary_state_ids | user.tutor_state_ids).ids)]
     ```
   - **Admin:** `[(1, '=', 1)]`

### C. Vista de Búsqueda y Filtros (`gestion_proyectos_views.xml`)
- Incorporar `view_slide_project_search` en `gestion_proyectos_views.xml`:
  - Búsqueda por Nombre, Líder, Estado y Curso.
  - Filtros rápidos: "Mis Proyectos Asignados", "Con Entregables Pendientes".
  - Agrupación por: Estado (`state_id`), Curso (`channel_id`), Fase (`phase_id`).

### D. Escenarios de Aceptación (Given - When - Then)
- **Given:** Un usuario con rol Tutor y estados asignados `[Sucre]`.
- **When:** Ingresa a "Gestión de Participantes" > "Proyectos".
- **Then:** Odoo únicamente lista proyectos cuyo `state_id` o `leader_state_id` pertenezca al estado Sucre (o donde esté explícitamente asignado en `tutor_ids`), bloqueando completamente la visibilidad de proyectos de otros estados (Zulia, Falcón, Miranda, etc.).

---

## 7. Ergonomía de Revisión de Fases y Entregables del Tutor (`slide.project.deliverable`)

### A. Diagnóstico de la Problemática
1. **Acceso indebido a definiciones de campos:** En la pestaña "Revisión Campo por Campo" y "Tablas Dinámicas", la columna "Pregunta" / "Tabla" (`field_id`) es un `Many2one` que por defecto genera un enlace hipertexto interactivo, permitiendo al evaluador hacer clic y abrir/modificar la configuración estructural de la plantilla del proyecto (`slide.project.form.field`).
2. **Truncamiento de respuestas extensas:** El campo computado `display_value` fue definido originalmente como `fields.Char`, lo que fuerza al cliente web de Odoo (OWL) a truncar el contenido en una sola línea con puntos suspensivos (`...`), obligando al tutor a pasar el cursor por encima para ver un tooltip emergente incómodo.
3. **Botón 'Agregar línea' innecesario:** En relaciones `Many2many`, Odoo despliega el botón de creación/vinculación de líneas si no se restringe mediante `create="false"` y `options="{'no_create': True}"`.

### B. Especificación de Cambios Técnicos
1. **Modelos (`slide_project_form.py`):**
   - En `SlideProjectFormValue`:
     - Modificar `display_value = fields.Text(string='Respuesta', compute='_compute_display_value')`
   - En `SlideProjectFormCompositeRow`:
     - Modificar `display_value = fields.Text(string='Resumen de Fila', compute='_compute_display_value')`
2. **Vistas (`gestion_proyectos_views.xml`):**
   - En `<field name="field_id">`:
     - Agregar `options="{'no_open': True, 'no_create': True, 'no_create_edit': True}"` para que se renderice como texto estático sin enlace ni apertura de formulario.
   - En `<field name="display_value">`:
     - Agregar `widget="text"`, `class="text-wrap text-break"` y estilos de envoltura de texto para que las respuestas de múltiples párrafos se lean de forma completa y fluida.
   - En `<tree>` de `form_value_ids` y `composite_row_ids`:
     - Configurar `create="false" delete="false"` y añadir en el campo contenedor `options="{'no_create': True, 'no_open': True}"` para eliminar por completo el botón "Agregar línea".

### C. Escenarios de Aceptación (Given - When - Then)
- **Given:** Un tutor revisando un entregable de proyecto con respuestas de texto de más de 200 caracteres.
- **When:** Visualiza la pestaña "Revisión Campo por Campo".
- **Then:**
  1. El campo "Pregunta" es texto plano de sólo lectura y no permite hacer clic ni abrir la configuración del campo.
  2. La respuesta del estudiante se despliega en su totalidad con salto de línea natural y legible sin truncamiento con puntos suspensivos.
  3. No aparece la opción "Agregar línea" al final de la tabla.



