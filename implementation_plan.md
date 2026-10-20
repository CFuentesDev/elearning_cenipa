# Plan de Implementación (SDD) - Visualización, Descarga e Impresión Segura de Proyectos PDF

## 1. Diagnóstico del Problema y Causa Raíz

### Contexto
Al presionar el botón "Imprimir PDF" en el formulario dinámico del proyecto (`dynamic_project_form.js`), el navegador del usuario abre una pestaña hacia la URL:
`https://plataformaeducativa.cenipa.gob.ve/report/pdf/custom_quiz_elearning.report_slide_project/247`
resultando en una pantalla de error del servidor, 403 Acceso Denegado o redirección forzada a la pantalla de Login.

### Causa Raíz
1. **Ruta Nativa de Reporte sin Elevación de Privilegios (`sudo()`):**
   - El botón en el frontend utilizaba el enlace nativo de reportes de Odoo:
     `<a t-attf-href="/report/pdf/custom_quiz_elearning.report_slide_project/{{props.projectId}}" target="_blank">`
   - En el controlador base de Odoo (`ReportController.report_routes`), la generación del reporte ejecuta:
     `report.with_context(context)._render_qweb_pdf(reportname, docids, data=data)`
     bajo el entorno directo del usuario en sesión (`request.env`), sin elevación `sudo()`.
2. **Restricción de Reglas de Acceso y ACLs en `slide.project`:**
   - En `custom_quiz_elearning/security/ir.model.access.csv`, los estudiantes (usuarios portal `base.group_portal` o usuarios base sin rol administrativo) **no** tienen permisos de lectura directa ORM sobre `slide.project` para evitar exposición de registros en el backend de Odoo.
   - La seguridad en el formulario web se gestiona mediante control de acceso a nivel de controlador (`_check_project_access`), operando con `.sudo()`.
   - Al ser invocado a través de `/report/pdf/...`, Odoo evalúa las reglas de seguridad ORM y genera inmediatamente una excepción `AccessError`, redirigiendo al usuario al login o presentando la pantalla de error 403.
3. **Ausencia de Encabezado `Content-Disposition` con Nombre de Archivo:**
   - La ruta nativa responde únicamente con `Content-Type: application/pdf`, sin encabezado `Content-Disposition` específico con el nombre del proyecto, lo que impide que el visor del navegador asigne el nombre del archivo al descargarlo o imprimirlo.
4. **Dependencia Frágil de `request.env` en la Plantilla QWeb:**
   - En `addons/custom_quiz_elearning/reports/slide_project_report.xml` (línea 431), la búsqueda de plantillas de respaldo utiliza `request.env['slide.project.form.template']`. Si el reporte es renderizado fuera de una petición web (o si `request` es nulo), se produce un error de ejecución.

---

## 2. Especificación Técnica de la Solución (Spec-Driven Development)

### A. Endpoint Seguro en Controlador: `addons/custom_quiz_elearning/controllers/project_form_controller.py`

Se implementa una ruta dedicada y retrocompatible con elevación `sudo()` controlada:

- **Rutas HTTP Soportadas:**
  - `/project/report/pdf/<int:project_id>` (Ruta principal del sistema)
  - `/project/<int:project_id>/report/pdf` (Alias REST semántico)
  - `/report/pdf/custom_quiz_elearning.report_slide_project/<int:project_id>` (Intercepción retrocompatible para solicitudes legacy)
- **Métodos y Seguridad:**
  - `type='http'`, `auth='user'`, `website=True`
- **Flujo de Ejecución:**
  1. Obtener el proyecto mediante `request.env['slide.project'].sudo().browse(project_id)`. Si no existe, lanzar `werkzeug.exceptions.NotFound`.
  2. Evaluar permisos mediante `self._check_project_access(project)`. Si el usuario no es Líder del proyecto, participante miembro, tutor asignado, coordinador regional de su estado o administrador, retornar error `AccessError(403)`.
  3. Cargar la acción de reporte `custom_quiz_elearning.action_report_slide_project` y renderizar el contenido con `report_action.sudo()._render_qweb_pdf([project.id])`.
  4. Sanitizar el nombre del proyecto para el archivo:
     ```python
     clean_name = re.sub(r'[\\/*?:"<>|]', '_', project.name or 'Proyecto').strip()
     clean_name = re.sub(r'\s+', ' ', clean_name).strip('. ')
     filename = f"Proyecto_{clean_name}_{project.id}.pdf"
     ```
  5. Configurar `Content-Disposition`:
     - Por defecto: `inline; filename="{filename}"` (abre el visor de PDF en el navegador listo para leer o imprimir).
     - Si se pasa parámetro `?download=1` o `?download=true`: `attachment; filename="{filename}"`.
  6. Retornar `request.make_response(pdf_content, headers=headers)`.

### B. Actualización en Componente OWL: `addons/custom_quiz_elearning/static/src/js/dynamic_project_form.js`

- Actualizar el elemento `<a>` del botón "Imprimir PDF":
  ```xml
  <a t-attf-href="/project/report/pdf/{{props.projectId}}" target="_blank" class="btn btn-secondary btn-lg px-5 shadow-sm text-white mb-2" t-att-class="state.isReadonly ? '' : 'ml-3'" title="Imprimir o Descargar Proyecto Completo (PDF)">
      <i class="fa fa-print mr-2"></i>
      <t t-esc="'Imprimir PDF'"/>
  </a>
  ```

### C. Robustecimiento de Plantilla QWeb: `addons/custom_quiz_elearning/reports/slide_project_report.xml`

- En la línea 431, sustituir:
  `request.env['slide.project.form.template'].sudo().search([], limit=1)`
  por:
  `doc.env['slide.project.form.template'].sudo().search([], limit=1)`
  garantizando que la obtención de la plantilla sea resiliente a cualquier contexto de ejecución.

---

## 3. Escenarios de Aceptación (Given - When - Then)

### Escenario 1: Estudiante participante imprime o visualiza su PDF
- **Given:** Un estudiante participante o líder del proyecto con ID `247` ha iniciado sesión.
- **When:** Hace clic en el botón "Imprimir PDF" en el formulario del proyecto.
- **Then:** Se abre una pestaña nueva en `/project/report/pdf/247`, el servidor responde HTTP 200 con `Content-Type: application/pdf`, `Content-Disposition: inline; filename="Proyecto_..._247.pdf"`, y el visor del navegador muestra el documento con portada, ficha, banners de fase y resumen financiero listo para imprimir o guardar.

### Escenario 2: Acceso retrocompatible a la URL anterior
- **Given:** Un usuario hace clic en un marcador previo o la URL `https://plataformaeducativa.cenipa.gob.ve/report/pdf/custom_quiz_elearning.report_slide_project/247`.
- **When:** El servidor procesa la petición HTTP.
- **Then:** El controlador intercepta la ruta, valida los permisos del usuario con `_check_project_access`, genera el PDF con `sudo()` y lo entrega limpiamente con código HTTP 200 sin arrojar error 403 ni redirección de login.

### Escenario 3: Acceso no autorizado a proyecto ajeno
- **Given:** Un estudiante intenta acceder al PDF de un proyecto en el cual no es líder ni participante.
- **When:** Solicita `/project/report/pdf/<id_ajeno>`.
- **Then:** `_check_project_access` rechaza la solicitud y Odoo deniega el acceso con `AccessError`.

### Escenario 4: Descarga directa de archivo
- **Given:** Un usuario solicita `/project/report/pdf/247?download=1`.
- **When:** El servidor procesa el parámetro `download`.
- **Then:** La cabecera `Content-Disposition` se entrega como `attachment; filename="Proyecto_..._247.pdf"`, provocando la descarga directa del archivo en el equipo del usuario.

---

## 4. Checklist de Tareas

- [ ] Modificar `addons/custom_quiz_elearning/controllers/project_form_controller.py` para agregar la función y rutas `download_project_report_pdf`.
- [ ] Modificar `addons/custom_quiz_elearning/static/src/js/dynamic_project_form.js` para enlazar el botón a `/project/report/pdf/{{props.projectId}}`.
- [ ] Modificar `addons/custom_quiz_elearning/reports/slide_project_report.xml` sustituyendo `request.env` por `doc.env`.
- [ ] Verificar sintaxis Python y JavaScript.
- [ ] Actualizar documentación Wiki `/context` y registrar en `context/log.md` mediante `append_log.py`.
