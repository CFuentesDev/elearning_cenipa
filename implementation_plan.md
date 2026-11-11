# Implementation Plan - Resolución de AccessError en slide.project y Reporte PDF (QWeb)

## 1. Problema Identificado
Al intentar generar, descargar o visualizar el reporte PDF oficial de un proyecto (`slide.project`) en e-Learning, usuarios estudiantes (grupo `base.group_portal`, ej. usuario ID 2274 `kimberly yuslay alvarez`) reciben el siguiente error de Odoo:
```
odoo.exceptions.AccessError: No puedes ingresar a los registros 'Proyecto de Curso' (slide.project)
Se permite esta operación para los grupos siguientes:
	- Gestión de Participantes/Administrador
	- Gestión de Participantes/Regional
	- Gestión de Participantes/Tutor
...
Template: 2482 (custom_quiz_elearning.report_slide_project)
Path: /t/t/t/t/div/div[2]/div[2]/t[1]
Node: <t t-if="doc.participant_ids"/>
```

### Causa Raíz
1. **Mecanismo de Renderizado de Reportes en Odoo 15 (`ir.actions.report`):**
   En `_get_rendering_context` de `ir_actions_report.py`, Odoo fuerza deliberadamente la evaluación de los registros con el contexto del usuario real:
   ```python
   # _render_ may be executed in sudo but evaluation context as real user
   docs = self.env[self.model].sudo(False).browse(docids)
   ```
2. **Ausencia de Permisos ACL (`ir.model.access.csv`) para Portal:**
   El modelo `slide.project` y sus modelos asociados (`slide.project.phase`, `slide.project.deliverable`, `cenipa.plan.*`, `slide.project.form.*`) no tienen otorgado permiso de lectura para el grupo `base.group_portal`.
3. **Ausencia de Parser Personalizado (`AbstractModel`):**
   Al no existir una clase `report.custom_quiz_elearning.report_slide_project` que defina `_get_report_values`, Odoo cae en la rama genérica que hace `sudo(False)`.

---

## 2. Especificación Técnica (SDD)

### A. Parser de Reporte QWeb (`models/slide_project.py` o dedicado)
- **Modelo:** `report.custom_quiz_elearning.report_slide_project` (`models.AbstractModel`)
- **Método:** `_get_report_values(self, docids, data=None)`
- **Contrato:**
  - Recibe `docids` (lista de IDs de `slide.project`).
  - Obtiene los registros con elevación `sudo()`:
    ```python
    docs = self.env['slide.project'].sudo().browse(docids)
    ```
  - Retorna diccionario con:
    ```python
    {
        'doc_ids': docids,
        'doc_model': 'slide.project',
        'docs': docs,
    }
    ```

### B. Matriz de Permisos ACL (`security/ir.model.access.csv`)
Agregar permisos de lectura para `base.group_portal` en:
- `slide.project`: `read=1, write=0, create=0, unlink=0`
- `slide.project.phase`: `read=1, write=0, create=0, unlink=0`
- `slide.project.deliverable`: `read=1, write=0, create=0, unlink=0`
- `cenipa.plan.transformation`: `read=1, write=0, create=0, unlink=0`
- `cenipa.plan.historic_axis`: `read=1, write=0, create=0, unlink=0`
- `cenipa.plan.strategic_line`: `read=1, write=0, create=0, unlink=0`
- `cenipa.plan.action_focus`: `read=1, write=0, create=0, unlink=0`
- `slide.project.form.template`: `read=1, write=0, create=0, unlink=0`
- `slide.project.form.field`: `read=1, write=0, create=0, unlink=0`
- `slide.project.form.field.option`: `read=1, write=0, create=0, unlink=0`
- `slide.project.form.composite.column`: `read=1, write=0, create=0, unlink=0`
- `slide.project.form.value`: `read=1, write=1, create=1, unlink=1`
- `slide.project.form.composite.row`: `read=1, write=1, create=1, unlink=1`
- `slide.project.form.composite.cell`: `read=1, write=1, create=1, unlink=1`

### C. Regla de Registro (`ir.rule`) para Portal (`security/security.xml`)
- **ID:** `rule_slide_project_portal`
- **Nombre:** `Ver proyectos propios como participante o líder (Portal)`
- **Modelo:** `model_slide_project`
- **Grupo:** `base.group_portal`
- **Dominio:**
  ```python
  ['|', ('participant_ids.partner_id', '=', user.partner_id.id), ('leader_id.partner_id', '=', user.partner_id.id)]
  ```
- **Permisos:** `read=True, write=False, create=False, unlink=False`

---

## 3. Escenarios de Aceptación (Given - When - Then)

- **Escenario 1 (Descarga de PDF por Estudiante Portal):**
  - **Given** una estudiante autenticada (ej. `yuslayalvarez91@gmail.com`, ID 2274) perteneciente a `base.group_portal` que forma parte de un proyecto.
  - **When** accede a la ruta de descarga `/project/report/pdf/<id>` o se renderiza el reporte `custom_quiz_elearning.report_slide_project`.
  - **Then** el reporte QWeb se renderiza sin lanzar `AccessError` y devuelve el flujo de bytes del archivo PDF.

- **Escenario 2 (Lectura ORM directa de campos en QWeb):**
  - **Given** el nodo `<t t-if="doc.participant_ids"/>` dentro de `report_slide_project`.
  - **When** el motor QWeb accede a `doc.participant_ids` durante el rendering.
  - **Then** el registro se lee exitosamente bajo `sudo()` o bajo la regla de portal sin disparar `AccessError`.

- **Escenario 3 (Aislamiento de Privacidad entre Estudiantes):**
  - **Given** un estudiante A y un proyecto perteneciente exclusivamente al estudiante B.
  - **When** el estudiante A intenta leer directamente el proyecto de B sin elevar privilegios.
  - **Then** la regla de registro `rule_slide_project_portal` bloquea el acceso.
