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
- En `portal_my_student_profile`:
  - Recibir parámetros `gate` y `redirect`.
  - Pasar `is_gate=bool(kw.get('gate'))` y `redirect_url=kw.get('redirect')` al contexto QWeb.
- En `portal_student_templates.xml`:
  - Si `is_gate` es True:
    - Renderizar un banner destacado (`alert alert-warning`) con icono `fa-exclamation-circle`:
      *"Ficha de Estudiante Requerida: Para desbloquear las lecciones de tus cursos, evaluaciones y certificados oficiales, completa los campos requeridos a continuación."*
    - Agregar campo `<input type="hidden" name="redirect" t-att-value="redirect_url"/>` dentro del formulario `form action="/my/student/update_profile"`.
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
- **Then:** El sistema procesa la inscripción, muestra el badge "Estás inscrito" y un aviso de "Ficha de Estudiante pendiente".

### Escenario 3: Bloqueo de Acceso a Lección (Gatekeeper)
- **Given:** Un usuario inscrito en un curso cuya ficha está incompleta.
- **When:** Intenta entrar a una lección `/slides/slide/leccion-1`.
- **Then:** El sistema intercepta el acceso y lo redirige a `/my/student/profile?gate=1&redirect=/slides/slide/leccion-1` con el banner de advertencia explicativo.

### Escenario 4: Completación de Ficha y Retorno Fluido
- **Given:** El usuario en `/my/student/profile?gate=1&redirect=/slides/slide/leccion-1`.
- **When:** Llena su fecha de nacimiento, sexo, ubicación, ente y contacto de emergencia, y hace clic en "Guardar Información Personal".
- **Then:** El sistema guarda los datos, `is_student_profile_completed` se convierte en `True`, y el usuario es redirigido automáticamente a `/slides/slide/leccion-1` con la lección desbloqueada.

---

## 5. Plan de Ejecución Paso a Paso
1. **Paso 3.1:** Actualizar `addons/custom_quiz_elearning/models/res_partner.py` con el campo y cómputo `is_student_profile_completed`.
2. **Paso 3.2:** Actualizar `addons/web_drivers/models/models.py` para sincronizar `vat` y `name` en el partner al registrarse.
3. **Paso 3.3:** Modificar `addons/web_drivers/views/views_extensions.xml` simplificando `auth_signup_fields_override` a los 4 campos esenciales.
4. **Paso 3.4:** Modificar `addons/web_drivers/controllers/controllers.py` ajustando validación en `AuthSignupHomeVat`.
5. **Paso 3.5:** Modificar `addons/custom_quiz_elearning/controllers/main.py` implementando el Gatekeeper en `slide_view`, `slide_quiz_submit` y `track_video_time`.
6. **Paso 3.6:** Modificar `addons/custom_quiz_elearning/controllers/portal_student.py` y `portal_student_templates.xml` con soporte de `gate`, `redirect` y banner visual.
7. **Paso 3.7:** Modificar `addons/custom_quiz_elearning/views/website_slides_templates.xml` para mostrar el aviso de ficha pendiente en el sidebar del curso.
8. **Paso 3.8:** Verificar sintaxis de Python con `py_compile`.
9. **Paso 4:** Actualizar documentación en Wiki `/context` y registrar log atómico con `append_log.py`.
