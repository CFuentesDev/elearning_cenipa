# Auditoría Exhaustiva del Sistema de Certificados y Certificación Automática

**Fecha de Auditoría:** 2026-08-28  
**Módulos Involucrados:** `custom_certificate`, `auto_certification`, `custom_quiz_elearning`, `website_slides_survey`, `survey`  
**Rutas Principales:**
- `addons/custom_certificate/`
- `addons/auto_certification/`
- `addons/custom_quiz_elearning/`

---

## 1. Arquitectura General y Flujo de Emisión

El sistema de certificación del campus CENIPA se compone de dos módulos principales desarrollados sobre Odoo:

```mermaid
graph TD
    A[Estudiante completa contenidos en slide.channel] --> B[Hook en slide.slide.partner write/create]
    A --> C[Hook en WebsiteSlidesCustom.channel Controller]
    B --> D[SlideChannel._check_and_generate_auto_certification]
    C --> D
    D -->|Todas las slides completas| E[Crear/Verificar survey.user_input done y scoring_success=True]
    E --> F[Marcar slide.slide.partner de la certificación completed=True]
    F --> G[Habilitar botón 'Descargar mi Certificación' en Web/Portal]
    G --> H[Ruta /survey/survey_id/get_certification]
    H --> I[QWeb Report: survey.certification_report_view]
    I --> J{Plantilla Seleccionada?}
    J -->|custom_1| K[custom_certificate.report_certificate_custom_1_document]
    J -->|custom_2| L[custom_certificate.report_certificate_custom_2_document]
    J -->|Estándar Odoo| M[survey.certification_report_view_layout]
```

### Componentes Clave:
1. **`custom_certificate`**:
   - Extiende `survey.survey` añadiendo dos diseños al campo `certification_report_layout`: `custom_1` ("Plantilla Personalizada") y `custom_2` ("Plantilla Personalizada 2").
   - Sobrescribe la plantilla QWeb `survey.certification_report_view` para redirigir la renderización a los templates independientes `report_certificate_custom_1_document` y `report_certificate_custom_2_document`.
   - Incluye hojas de estilo `report_styles.css` con fondos gráficos institucionales de 2 páginas (`fondo.png` y `fondo_2.png`).
2. **`auto_certification`**:
   - Añade el tipo de puntuación `auto_pass` a `survey.survey` (`scoring_type`).
   - Añade el campo computado/almacenado `is_auto_pass_certification` a `slide.slide`.
   - Implementa `SlideChannel._check_and_generate_auto_certification` para otorgar la certificación en el momento en que el alumno completa todas las lecciones del curso sin necesidad de presentar un examen de encuesta manual.

---

## 2. Hallazgos Críticos y Diagnóstico Técnico

### 🔴 Hallazgo 1: Textos, Cursos, Horas y Fechas Completamente Estáticos (Hardcoded)
Las plantillas QWeb actuales no leen la información dinámica del curso ni de la base de datos, lo que provoca que **todos los estudiantes que descarguen certificados obtengan el mismo texto fijo independientemente del curso**:

- **En Plantilla 1 (`report_certificate_custom_1_document`):**
  - **Página 1 (Líneas 59-60):**
    ```xml
    Por su participación en el Programa de Formación Técnica Especializada en Pesca y Acuicultura. Con una duración de 40 horas académicas; Con inicio 16 de Septiembre al 30 de Octubre de 2025.
    ```
  - **Página 2 (Líneas 100-176):** Pensum estático de 5 años ("1° AÑO", "2° AÑO", ..., "5° AÑO").
  - **Firmante (Líneas 76-79):** `ING. ERIC RICARDO MARTÍNEZ GÓMEZ - DIRECTOR EJECUTIVO`.

- **En Plantilla 2 (`report_certificate_custom_2_document`):**
  - **Página 1 (Líneas 220-222):**
    ```xml
    Por su participación en el Taller Formativo "Ordenamiento Pesquero".
    Con una duración de 24 horas académicas; Con inicio 21 de Octubre al 11 de Diciembre de 2025.
    ```
  - **Página 2 (Líneas 276-303):** Temáticas fijas 1 a 7 de Ordenamiento Pesquero.
  - **Firmantes (Líneas 241 y 252-255):** Firmas fijas con error tipográfico en la etiqueta de facilitador: `FACILITARON DEL TALLER FORMATIVO` (en vez de `FACILITADOR`) y `Biol . Juan Nicolas Alvarado` (espacio indebido antes del punto).

---

### 🔴 Hallazgo 2: Error de Cédula de Identidad (`vat` vs `cenipa_id_card`)
En ambas plantillas se lee la cédula mediante:
```xml
<span t-esc="user_input.partner_id.vat or 'SIN CEDULA'"/>
```
- En el sistema CENIPA, el perfil del estudiante (`custom_quiz_elearning`) guarda la cédula en los campos `partner_id.cenipa_id_card_prefix` y `partner_id.cenipa_id_card` (ej. `V` y `12345678`).
- El campo estándar `vat` suele estar vacío si el usuario no fue creado con RIF/VAT de facturación.
- **Consecuencia:** Los estudiantes visualizan **`SIN CEDULA`** en su certificado impreso a pesar de haber registrado su número de cédula en el portal.

---

### 🔴 Hallazgo 3: Inversión y Errores Estructurales de CSS y Saltos de Página QWeb/wkhtmltopdf

1. **Inversión de clase `page-two`:**
   - En `report_styles.css`:
     ```css
     .page-two {
         page-break-before: always;
         padding: 50px 100px;
     }
     ```
   - En el XML (Línea 32 y Línea 192), la clase `page-two` está colocada en el `div` de la **Página 1**, mientras que la **Página 2** (Línea 87 y Línea 265) tiene la clase genérica `article`.
   - **Consecuencia:** wkhtmltopdf fuerza un salto de página antes de comenzar la primera página, lo que genera una **primera página en blanco** o desplazamiento vertical no deseado.

2. **Estructura HTML rota en `custom_2` (Líneas 194-203):**
   ```xml
   <div class="o_survey_certificate_container">
   <div class="o_survey_certificate_container custom_certificate_one">
       <div class="o_survey_certificate_bg">
           <div class="o_survey_certificate_content">
           <!-- Comentarios debug -->
           </div>
           <div class="certification-top" ...> ... </div>
   ```
   - El `<div>` de `o_survey_certificate_content` se cierra prematuramente en la línea 203 dejando todo el contenido del certificado fuera de su contenedor de layout.
   - Hay etiquetas `<div>` duplicadas y desalineadas.

3. **Clase de fondo incorrecta en Página 2 de `custom_2`:**
   - En la línea 266 se aplica `class="o_survey_certificate_container custom_certificate_one"` en lugar de `custom_certificate_two`, aplicando el fondo frontal `fondo.png` en el reverso del certificado en lugar de `fondo_2.png`.

---

### 🟡 Hallazgo 4: Definición Duplicada de Método en `auto_certification/models/slide_channel.py`
En las líneas 9 a 12:
```python
def _check_and_generate_auto_certification(self, slide, partner):
    print(f"AutoCertification: Checking requirements for partner {partner.name} (ID: {partner.id}) on slide {slide.id}", flush=True)
def _check_and_generate_auto_certification(self, slide, partner):
    """Lógica interna de validación y marcado de certificación automática"""
```
El primer método queda sobrescrito inmediatamente por la segunda definición en tiempo de carga del intérprete.

---

### 🟡 Hallazgo 5: Archivo Huérfano `addons/custom_certificate/views/survey_reports.xml`
- Declara una acción de reporte `custom_certification_report` apuntando a `custom_elearning_certification_template.custom_certification_report_view`.
- No está incluido en la clave `'data'` de `__manifest__.py`.
- Si se incluyera provocaría un error de carga por referencia a un módulo inexistente (`custom_elearning_certification_template`).

---

### 🟡 Hallazgo 6: Ausencia de Mecanismo de Validación / Verificación Pública (QR / Hash)
- Los certificados emitidos no contienen código QR ni URL de validación de autenticidad para terceros (ej: empleadores, ministerios, instituciones).

---

## 3. Matriz Comparativa de Plantillas

| Característica | Plantilla Estándar Odoo | Plantilla 1 (`custom_1`) | Plantilla 2: Taller Formativo Ordenamiento Pesquero (`custom_2`) | Plantilla 3: Certificaciones Contenido (`custom_3`) | Plantilla 4: Certificación Curso (`custom_4`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Diseño / Branding** | Genérico Odoo | Fondo oficial CENIPA (2 Páginas) | Fondo oficial CENIPA (2 Páginas) | Fondo oficial CENIPA (Página Única) | Fondo oficial CENIPA (Página Única) |
| **Nombre del Estudiante** | Dinámico (`partner_id.name`) | Dinámico (`p.name`) | Dinámico (`p.name`) | Dinámico (`p.name`) | Dinámico (`p.name`) |
| **Cédula de Identidad** | No incluida | Dinámica (`cenipa_id_card`/`vat`) | Dinámica (`cenipa_id_card`/`vat`) | Dinámica (`cenipa_id_card`/`vat`) | Dinámica (`cenipa_id_card`/`vat`) |
| **Nombre del Curso** | Dinámico (`survey_id.title`) | **Fijo:** Programa Formación Técnica | **Fijo:** Taller Ordenamiento Pesquero | **Dinámico:** Canal/Encuesta de origen | **Dinámico:** Canal/Encuesta de origen |
| **Duración / Horas** | No incluida | **Fijo:** 40 horas académicas | **Fijo:** 24 horas académicas | N/A (Contenidos aprobados) | N/A (Requerimientos aprobados) |
| **Fechas del Curso** | Fecha de certificación | **Fijo:** 16 Sept - 30 Oct 2025 | **Fijo:** 21 Oct - 11 Dic 2025 | Conforme a lecciones aprobadas | Conforme a lecciones aprobadas |
| **Reverso (Pág 2)** | No disponible | Pensum 1° a 5° año | 7 Temáticas Ordenamiento | No (Página única) | No (Página única) |
| **Firmantes** | No incluidos | 1 Firma (Director Ejecutivo) | 2 Firmas (Director + Facilitador) | 2 Firmas (Director + Coordinación) | 2 Firmas (Director + Facilitador/Coord) |

---

## 4. Referencias y Documentación Relacionada
- [Índice General de la Base de Conocimiento](index.md)
- [Módulo Odoo: Custom Certificate](diataxis/modules/module_custom_certificate.md)
- [Módulo Odoo: Auto Certification](diataxis/modules/module_auto_certification.md)
- [Módulo Odoo: Custom Quiz E-learning](diataxis/modules/module_custom_quiz_elearning.md)
