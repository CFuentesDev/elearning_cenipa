# Especificación Técnica: Plantilla Oficial y Formato Base de Proyectos CENIPA

## Visión General
El sistema de Proyectos de Diplomado en Odoo CENIPA combina un **modelo estático de Ficha Básica** (`slide.project`) con un **motor de formularios dinámicos y tabulares** (`slide.project.form.template`, `slide.project.phase`, `slide.project.form.field`).

La **Plantilla Oficial: Proyecto de Diplomado** estructura el proceso de formulación, desarrollo y evaluación de proyectos de los estudiantes a través de **5 Fases Secuenciales**, evaluadas por tutores regionales mediante el flujo de entregables (`slide.project.deliverable`) e impresas bajo estándares de formato académico (APA).

---

## 1. Modelo Base del Proyecto (`slide.project`)

El modelo `slide.project` encapsula los metadatos institucionales y territoriales del proyecto:

```mermaid
classDiagram
    class SlideProject {
        +Char name
        +Text description
        +Many2one channel_id
        +Date start_date
        +Selection funding_source
        +Monetary total_amount_current_year
        +Many2one coordinator_id
        +Many2one transformation_id (7T)
        +Many2one historic_alignment_axis_id
        +Many2one strategic_impulse_line_id
        +Many2one action_focus_id
        +Many2one state_id
        +Many2one municipality_id
        +Many2one parish_id
        +Char commune_code
        +Char commune_name
        +Text commune_location
        +Many2one leader_id
        +Many2many participant_ids
        +Many2many tutor_ids
        +Many2one phase_id
        +Many2one form_template_id
    }
    class SlideProjectDeliverable {
        +Many2one project_id
        +Many2one phase_id
        +Many2one author_id
        +Binary file_data
        +Binary corrected_file_data
        +Selection state
        +Html observations
        +Many2many form_value_ids
        +Many2many composite_row_ids
    }
    SlideProject "1" --> "*" SlideProjectDeliverable
```

### Secciones de la Ficha Básica:
1. **Identificación y Curso:** Nombre del proyecto, descripción de la situación actual, curso (`slide.channel`), líder del proyecto (`leader_id`) y equipo de participantes (`participant_ids`). *Regla de integridad: Un participante no puede pertenecer a más de un proyecto simultáneamente.*
2. **Coordinación y Tutoría:** Responsable Tutor (`coordinator_id`) con datos de contacto (Cédula, Correo, Teléfono) y lista de Tutores Asignados (`tutor_ids`) filtrados por estado regional y credenciales de tutor (`is_tutor = True`).
3. **Presupuesto Inicial:** Fuente de financiamiento (`publico`, `privado`, `comunal`, `mixto`) y monto total estimado en moneda corriente.
4. **Plan de la Patria (7T):** Jerarquía de alineación estratégica:
   - Transformación (`cenipa.plan.transformation`)
   - Eje de Alineación Histórica (`cenipa.plan.historic_axis`)
   - Línea de Impulso Estratégica (`cenipa.plan.strategic_line`)
   - Foco de Acción (`cenipa.plan.action_focus`)
5. **Localización Geográfica y Comunal:** Estado (`state_id`), Municipio (`municipality_id`), Parroquia (`parish_id`), Código de Comuna (`commune_code`), Nombre de Comuna (`commune_name`) y Dirección Exacta Comunal (`commune_location`).

---

## 2. Estructura de la "Plantilla Oficial: Proyecto de Diplomado"

La plantilla dynamic form asignada al curso (`project_template_id`) comprende 5 fases obligatorias:

```mermaid
graph TD
    P1["Fase I: Datos Generales (Seq: 10)"] --> P2["Fase II: Indicadores del Proyecto (Seq: 20)"]
    P2 --> P3["Fase III: FODA e Impacto Ambiental (Seq: 30)"]
    P3 --> P4["Fase IV: Acciones Específicas y Financiamiento (Seq: 40)"]
    P4 --> P5["Fase V: Presupuesto Detallado (Seq: 50)"]
```

### Fase I: Datos Generales (Secuencia 10)
| Campo | Tipo | Opciones / Columnas / Configuración |
| :--- | :--- | :--- |
| **Sector** | `selection` | `['Pesca y Acuicultura']` |
| **Sub-sector** | `selection` | `['Pesca Sostenible', 'Acuicultura Marina', 'Piscicultura Continental', 'Cadena de Valor']` |
| **Relación con posibles aliados** | `composite` (Tabla) | • **Nombre** (`char`)<br>• **Rif / Cédula** (`char`)<br>• **Dirección** (`char`)<br>• **Cadena de Valor** (`selection`: Piscicultura Continental, Acuicultura Marina, Pesca Sostenible, Otro)<br>• **Tipo de Alianza** (`selection`: Financiera, Estratégica, Institucional, Tecnológica, Comercial) |
| **Empleos Masculinos Generados** | `integer` | Número entero |
| **Empleos Femeninos Generados** | `integer` | Número entero |
| **Beneficiarios Directos Masculinos** | `integer` | Número entero |
| **Beneficiarios Directos Femeninos** | `integer` | Número entero |
| **Beneficiarios Indirectos Masculinos** | `integer` | Número entero |
| **Beneficiarios Indirectos Femeninos** | `integer` | Número entero |
| **Objetivo General del Proyecto** | `text` | Texto multilínea (Propósito macro) |
| **Objetivos Específicos del Proyecto** | `composite` (Tabla) | • **Identificador** (`auto_sequence`, formato `OE-{0}`)<br>• **Descripción del Objetivo Específico** (`char`) |

---

### Fase II: Indicadores del Proyecto (Secuencia 20)
| Campo | Tipo | Opciones / Columnas / Configuración |
| :--- | :--- | :--- |
| **Planteamiento del problema** | `text` | Texto multilínea |
| **Causas complementarias** | `text` | Texto multilínea |
| **Justificación del proyecto** | `text` | Texto multilínea |
| **Indicadores** | `composite` (Tabla) | • **Descripción del Indicador** (`char`) |
| **Fecha de la Última Data** | `date` (Computado) | Fecha calculada automáticamente (`is_computed=True`, `compute_logic='last_project_update'`). Extrae la fecha más reciente en la que se guardó o actualizó información en el proyecto (respuestas, tablas o entregables). |
| **Tiempo de Impacto** | `selection` | `['Corto Plazo', 'Mediano Plazo', 'Largo Plazo']` |
| **Descripción del Bien o Servicio (resultados)** | `text` | Texto multilínea |
| **Meta del Proyecto** | `char` | Texto descriptivo de la meta física |
| **Unidad de Medida** | `char` | Texto descriptivo de la unidad (ej. Kg, Ton, Hectáreas) |
| **Distribución de la Meta Física del Proyecto** | `composite` (Tabla, `single_row=True`) | • 12 Columnas Mensuales: **Enero** a **Diciembre** (`float`)<br>• Columna Calculada: **Total** (`computed_sum_horizontal`) |

---

### Fase III: FODA e Impacto Ambiental (Secuencia 30)
| Campo | Tipo | Opciones / Columnas / Configuración |
| :--- | :--- | :--- |
| **Matriz FODA** | `composite` (Tabla) | • **Tipo** (`selection`: Fortaleza, Oportunidad, Debilidad, Amenaza)<br>• **Descripción** (`char`) |
| **Matriz de Impacto Ambiental** | `composite` (Tabla) | • **Descripción del Impacto** (`char`)<br>• **Naturaleza** (`selection`: Beneficioso, Perjudicial, No aplica)<br>• **Intensidad** (`selection`: Baja, Media, Alta, Muy alta, No aplica)<br>• **Momento** (`selection`: Largo plazo, Mediano plazo, Inmediato, Crítico, No aplica)<br>• **Persistencia** (`selection`: Fugaz, Temporal, Permanente, No aplica) |

---

### Fase IV: Acciones Específicas y Financiamiento (Secuencia 40)
| Campo | Tipo | Opciones / Columnas / Configuración |
| :--- | :--- | :--- |
| **Acciones Específicas** | `composite` (Tabla) | • **Acción Específica** (`char`)<br>• **Meta** (`float`)<br>• **Unidad de Medida** (`char`)<br>• **Ponderación (%)** (`float`)<br>• **Total ($)** (`float`) |
| **Distribución Financiera por Mes ($)** | `composite` (Tabla) | • **Acción Específica** (`correlative_selection` vinculado a la tabla de Acciones)<br>• 12 Columnas Mensuales: **Enero** a **Diciembre** (`float`)<br>• **Total ($)** (`computed_sum_horizontal`) |

---

### Fase V: Presupuesto Detallado (Secuencia 50)
| Campo | Tipo | Opciones / Columnas / Configuración |
| :--- | :--- | :--- |
| **Actividades (Formato Anteproyecto)** | `composite` (Tabla) | • **Identificador** (`auto_sequence`, formato `ACT{0:02d}`)<br>• **Actividad** (`char`)<br>• **Unidad de Medida** (`char`)<br>• **Meta Física** (`float`)<br>• **Empleos Directos** (`integer`)<br>• **Monto** (`float`, objetivo de sumatoria) |
| **Cantidad total del Proyecto (Monto)** | `computed_sum_table` | Sumatoria vertical reactiva enlazada a la columna `Monto` |
| **Desglose de Gastos por Actividad** | `composite` (Tabla) | • **Identificador Actividad** (`correlative_selection` vinculado a las Actividades)<br>• **Material o Servicio** (`char`)<br>• **Unidad de Medida** (`char`)<br>• **Cantidad** (`float`)<br>• **Costo Unitario** (`float`)<br>• **Total** (`computed_multiply`, $\text{Cantidad} \times \text{Costo Unitario}$) |

---

## 3. Flujo Operativo y Evaluación por Tutores

1. **Carga y Modificación por Estudiantes:**
   - A través de la vista web interactiva (componentes OWL en `website_slides_project.xml` y `dynamic_project_form.js`), el líder o los participantes guardan borradores y entregan su formulario para la fase activa o cualquier fase habilitada.
2. **Generación de Entregable (`slide.project.deliverable`):**
   - Se crea un registro de entregable vinculado a la fase, congelando las respuestas simples (`form_value_ids`), filas de tablas (`composite_row_ids`) y generando el comprobante en formato PDF.
   - El estado del entregable pasa formalmente a `delivered` (Entregado / En Revisión).
3. **Modo de Entrega Continua (`continuous_delivery_mode`):**
   - Para evitar cuellos de botella por falta temporal de tutores, el curso puede activar `continuous_delivery_mode = True` en `slide.channel`.
   - **Navegación Abierta de Fases:** Se habilita un selector superior interactivo (`phase-navigation-bar`) en el componente OWL que permite a los estudiantes conmutar entre las Fases I a V, cargar datos y guardar borradores de todas en paralelo.
   - **Sin Auto-Aprobación (Preservación del Rigor):** Al entregar cada fase, el entregable queda estrictamente en `delivered` (nunca `approved`). El sistema NO bloquea el avance; el estudiante puede continuar inmediatamente a la siguiente fase y entregarla.
4. **Revisión y Feedback por Tutores:**
   - Los tutores o evaluadores ingresan al backend y revisan campo por campo (`is_approved`). Si alguna línea no es aprobada, es mandatorio agregar un `tutor_comment` explicativo.
   - El veredicto del tutor define el estado final:
     - `approved`: Todas las filas/campos aprobados por evaluación humana.
     - `needs_modification`: Requiere corrección por parte del equipo, reactivando la edición en el portal del estudiante.
5. **Desbloqueo Secuencial Tradicional:**
   - En modo estándar (sin entrega continua), al marcar el entregable como `approved`, el método `write` de `slide.project.deliverable` avanza automáticamente el campo `phase_id` del proyecto a la siguiente fase.

---

## 4. Seguridad, Aislamiento y Reglas de Negocio

1. **Aislamiento Estricto por Proyecto (`_check_project_access`):**
   - El acceso de lectura, modificación de borrador (`/project/form/submit`) y entrega (`/project/form/deliver`) está restringido exclusivamente a:
     - Administradores (`base.group_system`, `group_gestion_participantes_admin`).
     - Líder del proyecto (`project.leader_id.partner_id`).
     - Participantes asignados al proyecto (`project.participant_ids`).
     - Tutores evaluadores asignados (`project.tutor_ids`).
   - Se prohíbe el acceso cruzado entre estudiantes del mismo curso que no formen parte del equipo de proyecto.

2. **Resolución Unificada de Plantilla (`form_template_id` vs `project_template_id`):**
   - Tanto controladores, componentes OWL como el reporte QWeb APA resuelven la plantilla activa bajo la política:
     `template = project.form_template_id or project.channel_id.project_template_id`
   - Los entregables vinculan su fase a la plantilla del proyecto mediante el campo computado `project_template_id` con dominio `[('template_id', '=', project_template_id)]`.

3. **Cálculos Dinámicos y Persistencia Tabular:**
   - `auto_sequence`: Generación reactiva de identificadores formateados (ej. `OE-1`, `ACT01`) mediante expresiones regulares compatibles con padding (`{0:02d}`).
   - `computed_sum_horizontal`: Suma reactiva por fila sincronizada en el payload de celdas (`composite_data`) y formateada para el reporte APA.
   - `computed_multiply`: Multiplicación horizontal automática de factores cuantitativos (ej. Cantidad × Costo Unitario).
   - `computed_sum_table`: Sumatoria vertical de tabla consolidada y persistida en `slide.project.form.value` para garantizar su disponibilidad tanto en backend como en el informe académico impreso.

---

## 5. Reporte Oficial Institucional y Académico
El sistema incluye la acción de reporte QWeb-PDF `custom_quiz_elearning.action_report_slide_project` (`slide_project_report.xml`) adaptada al diseño oficial de la plantilla institucional (Proyecto Algas), generando automáticamente el documento final con:
- **Cintillo Institucional en Encabezado:** Identidad oficial MPPESCA y CENIPA integrado de forma autónoma offline en base64 mediante `doc.get_cintillo_base64()`.
- **Portada Formal:** Título del proyecto entre comillas tipográficas, ubicación regional, nombres de participantes y fecha de presentación con salto de página formal.
- **Ficha Institucional Reestructurada:** Tablas formales de datos del equipo de coordinación (Líder, Tutor, C.I., Teléfono), desglose financiero en USD ($), tasa oficial BCV, contravalor en Bolívares (Bs.), localización territorial y comunal, y alineación jerárquica con el Plan de la Patria (7T).
- **Barras Banner de Fase (Fases I a V):** Barras horizontales en verde pastel (`#E2F0D9`) con badges laterales en azul marino (`#1B4965`) reflejando el veredicto del evaluador (`Aprobado`, `Entregado`, `Requiere Modificación`, `Sin Empezar`).
- **Tablas Compuestas con Semáforo y Paleta Institucional:**
  - *Matriz FODA:* Encabezado azul marino `#1B4965` y celdas de *Tipo* coloreadas semánticamente (Fortaleza en verde, Oportunidad en azul, Debilidad en ocre y Amenaza en carmín).
  - *Actividades, Acciones y Presupuesto:* Encabezados verde oliva (`#5C8032`), celdas alternadas y códigos de identificación resaltados (`OE-1`, `ACT01`).
- **Resumen Financiero y Bibliografía:** Tarjeta inferior de inversión consolidada con contravalor en divisas y moneda nacional al término de la Fase V, y bloque de cierre metodológico con referencias técnicas.

### 5.1 Arquitectura del Endpoint Seguro de Reporte y Descarga
Para sortear las restricciones de ACL ORM sobre estudiantes en portal y dotar al navegador de metadatos adecuados de archivo:
- **Controlador:** `ProjectFormController.download_project_report_pdf` (`addons/custom_quiz_elearning/controllers/project_form_controller.py`).
- **Rutas Expuestas:**
  - `/project/report/pdf/<int:project_id>` (Ruta canónica enlazada desde `dynamic_project_form.js`).
  - `/project/<int:project_id>/report/pdf` (Alias REST).
  - `/report/pdf/custom_quiz_elearning.report_slide_project/<int:project_id>` y `<string:docids>` (Intercepción retrocompatible).
- **Control de Acceso Centralizado:** Evalúa `self._check_project_access(project)`, autorizando únicamente a líderes, participantes miembros, tutores del curso, coordinadores regionales de su estado o administradores.
- **Elevación Controlada:** Renderiza el PDF mediante `report_action.sudo()._render_qweb_pdf([project.id])`.
- **Cabeceras HTTP y Ergonomía:**
  - `Content-Type: application/pdf`
  - `Content-Disposition: inline; filename="Proyecto_<nombre>_<id>.pdf"` (abre el visor PDF del navegador en nueva pestaña y preserva el nombre de archivo formal al presionar Guardar o Imprimir; si `?download=1`, conmuta a `attachment`).
  - `Cache-Control: no-cache, no-store, must-revalidate`.

---

## 6. Documentos Relacionados
- [Árbol y Modelos del Módulo custom_quiz_elearning](diataxis/modules/module_custom_quiz_elearning.md)
- [Solución a Columna Inexistente tras git pull en Odoo](odoo_module_upgrade_troubleshooting.md)
- [Auditoría Técnica del Sistema de Certificados](certification_system_audit.md)
- [Índice Principal de Documentación](index.md)


