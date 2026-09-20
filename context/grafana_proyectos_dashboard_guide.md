# Guía Técnica: Generación de Gráficos y Dashboard del Módulo de Proyectos en Grafana (Odoo CENIPA)

## Visión General
Esta guía documenta la arquitectura técnica, consultas SQL transaccionales en PostgreSQL optimizadas para Grafana, definición de variables de plantilla (*Templating*) y configuración visual para el monitoreo integral del **Módulo de Proyectos Socio-Productivos y Comunitarios de CENIPA** (`slide.project`).

El dashboard oficial provee visibilidad en tiempo real para directivos, coordinadores académicos y tutores sobre el ciclo de formulación de proyectos, distribución territorial, fuentes de financiamiento, alineación con el Plan de la Patria (7T) y control de entregables evaluados.

---

## 1. Variables de Plantilla en Grafana (Dashboard Templating)

Para que los filtros funcionen de forma reactiva e interactiva en la cabecera del dashboard, configurar las siguientes variables en **Dashboard Settings > Variables**:

| Variable | Tipo | Query / Definición | Multi-selección | Valor por Defecto |
| :--- | :--- | :--- | :---: | :--- |
| **`$Curso`** | Query | `SELECT name FROM slide_channel WHERE active = true ORDER BY name;` | Sí | `Diplomado de la Pesca y Acuicultura para Jóvenes` |
| **`$Estado`** | Query | `SELECT 'Todos' AS __text, 'Todos' AS __value UNION ALL SELECT name, name FROM res_country_state WHERE country_id = (SELECT id FROM res_country WHERE code = 'VE') ORDER BY __text;` | Sí | `Todos` |
| **`$Fase`** | Query | `SELECT 'Todas' AS __text, 'Todas' AS __value UNION ALL SELECT DISTINCT name, name FROM slide_project_phase ORDER BY __text;` | Sí | `Todas` |
| **`$FuenteFinanciamiento`** | Custom | `Todas, publico, privado, comunal, mixto` | No | `Todas` |
| **`$BuscarProyecto`** | Text box | Texto libre para filtrar por nombre o palabras clave | No | *(Vacío)* |

---

## 2. Indicadores Clave de Desempeño (KPIs / Stat Panels)

### KPI 1: Total de Proyectos Registrados
- **Tipo de Panel:** `Stat`
- **Color:** `#0077b6` (Azul institucional)
- **Consulta SQL:**
```sql
SELECT 
    COUNT(DISTINCT sp.id) AS "Total Proyectos"
FROM 
    slide_project sp
    INNER JOIN slide_channel sc ON sp.channel_id = sc.id
    LEFT JOIN res_country_state rgs ON sp.state_id = rgs.id
    LEFT JOIN slide_project_phase spp ON sp.phase_id = spp.id
WHERE 
    sc.name IN ($Curso)
    AND (rgs.name IN ($Estado) OR 'Todos' IN ($Estado))
    AND (spp.name IN ($Fase) OR 'Todas' IN ($Fase))
    AND (sp.funding_source IN ($FuenteFinanciamiento) OR 'Todas' IN ($FuenteFinanciamiento))
    AND sp.name ILIKE '%${BuscarProyecto}%';
```

### KPI 2: Estudiantes Activos en Equipos de Proyecto
- **Tipo de Panel:** `Stat`
- **Color:** `#023e8a` (Azul Marino CENIPA)
- **Consulta SQL:**
```sql
SELECT 
    COUNT(DISTINCT scp.partner_id) AS "Estudiantes en Proyectos"
FROM 
    slide_project_channel_partner_rel rel
    INNER JOIN slide_project sp ON rel.project_id = sp.id
    INNER JOIN slide_channel_partner scp ON rel.channel_partner_id = scp.id
    INNER JOIN slide_channel sc ON sp.channel_id = sc.id
    LEFT JOIN res_country_state rgs ON sp.state_id = rgs.id
    LEFT JOIN slide_project_phase spp ON sp.phase_id = spp.id
WHERE 
    sc.name IN ($Curso)
    AND (rgs.name IN ($Estado) OR 'Todos' IN ($Estado))
    AND (spp.name IN ($Fase) OR 'Todas' IN ($Fase))
    AND (sp.funding_source IN ($FuenteFinanciamiento) OR 'Todas' IN ($FuenteFinanciamiento))
    AND sp.name ILIKE '%${BuscarProyecto}%';
```

### KPI 3: Tasa de Aprobación de Entregables (%)
- **Tipo de Panel:** `Stat`
- **Unidad:** `percent (0-100)`
- **Thresholds:** Rojo `< 50%`, Naranja `50-79%`, Verde `>= 80%`
- **Consulta SQL:**
```sql
SELECT 
    ROUND(
        COALESCE(
            COUNT(CASE WHEN spd.state = 'approved' THEN 1 END)::numeric * 100.0 / NULLIF(COUNT(spd.id), 0), 
            0
        ), 1
    ) AS "Tasa Aprobación"
FROM 
    slide_project_deliverable spd
    INNER JOIN slide_project sp ON spd.project_id = sp.id
    INNER JOIN slide_channel sc ON sp.channel_id = sc.id
    LEFT JOIN res_country_state rgs ON sp.state_id = rgs.id
    LEFT JOIN slide_project_phase spp ON sp.phase_id = spp.id
WHERE 
    sc.name IN ($Curso)
    AND (rgs.name IN ($Estado) OR 'Todos' IN ($Estado))
    AND (spp.name IN ($Fase) OR 'Todas' IN ($Fase))
    AND (sp.funding_source IN ($FuenteFinanciamiento) OR 'Todas' IN ($FuenteFinanciamiento))
    AND sp.name ILIKE '%${BuscarProyecto}%';
```

### KPI 4: Presupuesto Total Proyectado Solicitado
- **Tipo de Panel:** `Stat`
- **Unidad:** `Currency (VED / Bolívares)`
- **Color:** `#2a9d8f` (Verde Esmeralda)
- **Consulta SQL:**
```sql
SELECT 
    COALESCE(SUM(sp.total_amount_current_year), 0) AS "Presupuesto Total"
FROM 
    slide_project sp
    INNER JOIN slide_channel sc ON sp.channel_id = sc.id
    LEFT JOIN res_country_state rgs ON sp.state_id = rgs.id
    LEFT JOIN slide_project_phase spp ON sp.phase_id = spp.id
WHERE 
    sc.name IN ($Curso)
    AND (rgs.name IN ($Estado) OR 'Todos' IN ($Estado))
    AND (spp.name IN ($Fase) OR 'Todas' IN ($Fase))
    AND (sp.funding_source IN ($FuenteFinanciamiento) OR 'Todas' IN ($FuenteFinanciamiento))
    AND sp.name ILIKE '%${BuscarProyecto}%';
```

### KPI 5: Comunas y Circuitos Comunales Impactados
- **Tipo de Panel:** `Stat`
- **Color:** `#e76f51` (Coral)
- **Consulta SQL:**
```sql
SELECT 
    COUNT(DISTINCT TRIM(LOWER(sp.commune_name))) AS "Comunas Impactadas"
FROM 
    slide_project sp
    INNER JOIN slide_channel sc ON sp.channel_id = sc.id
    LEFT JOIN res_country_state rgs ON sp.state_id = rgs.id
    LEFT JOIN slide_project_phase spp ON sp.phase_id = spp.id
WHERE 
    sc.name IN ($Curso)
    AND (rgs.name IN ($Estado) OR 'Todos' IN ($Estado))
    AND (spp.name IN ($Fase) OR 'Todas' IN ($Fase))
    AND (sp.funding_source IN ($FuenteFinanciamiento) OR 'Todas' IN ($FuenteFinanciamiento))
    AND sp.name ILIKE '%${BuscarProyecto}%'
    AND NULLIF(TRIM(sp.commune_name), '') IS NOT NULL;
```

---

## 3. Paneles Gráficos Principales

### Panel A: Avance de Proyectos por Fase de Formulación
Permite monitorear el flujo secuencial de proyectos a través de las 5 fases estándar (Diagnóstico, Planteamiento, Metodología, Factibilidad Económica, Resultados).
- **Tipo de Panel:** `Bar chart`
- **Orientación:** `Vertical`
- **X Tick Label Rotation:** `-30`
- **Show value:** `Always`
- **Consulta SQL:**
```sql
SELECT 
    COALESCE(spp.name, 'Sin Fase Asignada') AS "Fase", 
    COUNT(sp.id) AS "Cantidad de Proyectos"
FROM 
    slide_project sp
    INNER JOIN slide_channel sc ON sp.channel_id = sc.id
    LEFT JOIN slide_project_phase spp ON sp.phase_id = spp.id
    LEFT JOIN res_country_state rgs ON sp.state_id = rgs.id
WHERE 
    sc.name IN ($Curso)
    AND (rgs.name IN ($Estado) OR 'Todos' IN ($Estado))
    AND (spp.name IN ($Fase) OR 'Todas' IN ($Fase))
    AND (sp.funding_source IN ($FuenteFinanciamiento) OR 'Todas' IN ($FuenteFinanciamiento))
    AND sp.name ILIKE '%${BuscarProyecto}%'
GROUP BY 
    spp.sequence, spp.name
ORDER BY 
    spp.sequence NULLS LAST, spp.name;
```

---

### Panel B: Distribución Territorial Nacional (Proyectos por Estado)
Muestra la penetración federal de los proyectos pesqueros y acuícolas en los 24 estados del país.
- **Tipo de Panel:** `Bar chart`
- **Orientación:** `Horizontal`
- **X-Axis:** `Cantidad de Proyectos`
- **Y-Axis:** `Estado`
- **Show value:** `Always`
- **Consulta SQL:**
```sql
SELECT 
    COALESCE(UPPER(rgs.name), 'SIN ESTADO ASIGNADO') AS "Estado", 
    COUNT(sp.id) AS "Cantidad de Proyectos"
FROM 
    slide_project sp
    INNER JOIN slide_channel sc ON sp.channel_id = sc.id
    LEFT JOIN res_country_state rgs ON sp.state_id = rgs.id
    LEFT JOIN slide_project_phase spp ON sp.phase_id = spp.id
WHERE 
    sc.name IN ($Curso)
    AND (rgs.name IN ($Estado) OR 'Todos' IN ($Estado))
    AND (spp.name IN ($Fase) OR 'Todas' IN ($Fase))
    AND (sp.funding_source IN ($FuenteFinanciamiento) OR 'Todas' IN ($FuenteFinanciamiento))
    AND sp.name ILIKE '%${BuscarProyecto}%'
GROUP BY 
    rgs.name
ORDER BY 
    "Cantidad de Proyectos" DESC;
```

---

### Panel C: Alineación Estratégica con el Plan de la Patria (7T)
Distribución porcentual de los proyectos según los objetivos de transformación nacional.
- **Tipo de Panel:** `Pie chart (Donut)`
- **Display labels:** `Value` y `Percent`
- **Legend:** `Table (Right)`
- **Consulta SQL:**
```sql
SELECT 
    COALESCE(cpt.name, 'No Alineado') AS "Transformación (7T)", 
    COUNT(sp.id) AS "Proyectos"
FROM 
    slide_project sp
    INNER JOIN slide_channel sc ON sp.channel_id = sc.id
    LEFT JOIN cenipa_plan_transformation cpt ON sp.transformation_id = cpt.id
    LEFT JOIN res_country_state rgs ON sp.state_id = rgs.id
    LEFT JOIN slide_project_phase spp ON sp.phase_id = spp.id
WHERE 
    sc.name IN ($Curso)
    AND (rgs.name IN ($Estado) OR 'Todos' IN ($Estado))
    AND (spp.name IN ($Fase) OR 'Todas' IN ($Fase))
    AND (sp.funding_source IN ($FuenteFinanciamiento) OR 'Todas' IN ($FuenteFinanciamiento))
    AND sp.name ILIKE '%${BuscarProyecto}%'
GROUP BY 
    cpt.name
ORDER BY 
    "Proyectos" DESC;
```

---

### Panel D: Fuentes de Financiamiento
Identifica la estructura de capital prevista para la viabilidad de los proyectos.
- **Tipo de Panel:** `Pie chart (Donut)`
- **Colores Oficiales:**
  - `Público`: `#0077b6`
  - `Comunal`: `#2a9d8f`
  - `Privado`: `#e76f51`
  - `Mixto`: `#f4a261`
- **Consulta SQL:**
```sql
SELECT 
    CASE 
        WHEN sp.funding_source = 'publico' THEN 'Público'
        WHEN sp.funding_source = 'privado' THEN 'Privado'
        WHEN sp.funding_source = 'comunal' THEN 'Comunal'
        WHEN sp.funding_source = 'mixto' THEN 'Mixto'
        ELSE 'No Definido'
    END AS "Fuente de Financiamiento", 
    COUNT(sp.id) AS "Cantidad de Proyectos"
FROM 
    slide_project sp
    INNER JOIN slide_channel sc ON sp.channel_id = sc.id
    LEFT JOIN res_country_state rgs ON sp.state_id = rgs.id
    LEFT JOIN slide_project_phase spp ON sp.phase_id = spp.id
WHERE 
    sc.name IN ($Curso)
    AND (rgs.name IN ($Estado) OR 'Todos' IN ($Estado))
    AND (spp.name IN ($Fase) OR 'Todas' IN ($Fase))
    AND (sp.funding_source IN ($FuenteFinanciamiento) OR 'Todas' IN ($FuenteFinanciamiento))
    AND sp.name ILIKE '%${BuscarProyecto}%'
GROUP BY 
    sp.funding_source
ORDER BY 
    "Cantidad de Proyectos" DESC;
```

---

### Panel E: Estatus de Entregables por Fase (Stacked Bar)
Permite visualizar la carga de entregables clasificados en **Aprobados**, **En Revisión** y **Requiere Modificación** para cada fase.
- **Tipo de Panel:** `Bar chart`
- **Stacking:** `Stacked`
- **Colores por Serie:**
  - `Aprobados`: `#386641` (Verde)
  - `Entregados (En Revisión)`: `#0077b6` (Azul)
  - `Requiere Modificación`: `#e76f51` (Rojo teja)
- **Consulta SQL:**
```sql
SELECT 
    COALESCE(spp.name, 'Fase General') AS "Fase", 
    COUNT(CASE WHEN spd.state = 'approved' THEN 1 END) AS "Aprobados", 
    COUNT(CASE WHEN spd.state = 'delivered' THEN 1 END) AS "Entregados (En Revisión)", 
    COUNT(CASE WHEN spd.state = 'needs_modification' THEN 1 END) AS "Requiere Modificación"
FROM 
    slide_project_deliverable spd
    INNER JOIN slide_project sp ON spd.project_id = sp.id
    INNER JOIN slide_channel sc ON sp.channel_id = sc.id
    LEFT JOIN slide_project_phase spp ON spd.phase_id = spp.id
    LEFT JOIN res_country_state rgs ON sp.state_id = rgs.id
WHERE 
    sc.name IN ($Curso)
    AND (rgs.name IN ($Estado) OR 'Todos' IN ($Estado))
    AND (spp.name IN ($Fase) OR 'Todas' IN ($Fase))
    AND (sp.funding_source IN ($FuenteFinanciamiento) OR 'Todas' IN ($FuenteFinanciamiento))
    AND sp.name ILIKE '%${BuscarProyecto}%'
GROUP BY 
    spp.sequence, spp.name
ORDER BY 
    spp.sequence NULLS LAST, spp.name;
```

---

### Panel F: Carga y Evaluaciones Realizadas por Tutores
Métricas de productividad de los tutores evaluadores.
- **Tipo de Panel:** `Bar chart`
- **Orientación:** `Horizontal`
- **Consulta SQL:**
```sql
SELECT 
    COALESCE(rp.name, 'Sin Tutor Asignado') AS "Tutor Evaluador", 
    COUNT(spd.id) AS "Total Evaluaciones", 
    COUNT(CASE WHEN spd.state = 'approved' THEN 1 END) AS "Aprobados", 
    COUNT(CASE WHEN spd.state = 'needs_modification' THEN 1 END) AS "Con Observaciones"
FROM 
    slide_project_deliverable spd
    INNER JOIN slide_project sp ON spd.project_id = sp.id
    INNER JOIN slide_channel sc ON sp.channel_id = sc.id
    LEFT JOIN res_users ru ON spd.tutor_id = ru.id
    LEFT JOIN res_partner rp ON ru.partner_id = rp.id
    LEFT JOIN res_country_state rgs ON sp.state_id = rgs.id
    LEFT JOIN slide_project_phase spp ON sp.phase_id = spp.id
WHERE 
    sc.name IN ($Curso)
    AND (rgs.name IN ($Estado) OR 'Todos' IN ($Estado))
    AND (spp.name IN ($Fase) OR 'Todas' IN ($Fase))
    AND (sp.funding_source IN ($FuenteFinanciamiento) OR 'Todas' IN ($FuenteFinanciamiento))
    AND sp.name ILIKE '%${BuscarProyecto}%'
    AND spd.tutor_id IS NOT NULL
GROUP BY 
    rp.name
ORDER BY 
    "Total Evaluaciones" DESC;
```

---

### Panel G: Matriz Detallada de Monitoreo Individual
Tabla exhaustiva para auditoría rápida con paginación y ordenamiento.
- **Tipo de Panel:** `Table`
- **Opciones:** Show footer con recuento y suma.
- **Consulta SQL:**
```sql
SELECT 
    sp.id AS "ID", 
    sp.name AS "Nombre del Proyecto", 
    COALESCE(leader_part.name, 'Sin Líder') AS "Líder", 
    COALESCE(rgs.name, 'N/A') AS "Estado", 
    COALESCE(spp.name, 'N/A') AS "Fase Actual", 
    COALESCE(sp.funding_source, 'N/A') AS "Financiamiento", 
    COALESCE(sp.total_amount_current_year, 0) AS "Presupuesto (Bs)", 
    COUNT(DISTINCT rel.channel_partner_id) AS "Total Miembros", 
    COUNT(DISTINCT CASE WHEN spd.state = 'approved' THEN spd.id END) AS "Entregables Aprobados", 
    COUNT(DISTINCT spd.id) AS "Total Entregables", 
    TO_CHAR(sp.create_date, 'DD/MM/YYYY') AS "Fecha Creación"
FROM 
    slide_project sp
    INNER JOIN slide_channel sc ON sp.channel_id = sc.id
    LEFT JOIN slide_channel_partner leader_scp ON sp.leader_id = leader_scp.id
    LEFT JOIN res_partner leader_part ON leader_scp.partner_id = leader_part.id
    LEFT JOIN res_country_state rgs ON sp.state_id = rgs.id
    LEFT JOIN slide_project_phase spp ON sp.phase_id = spp.id
    LEFT JOIN slide_project_channel_partner_rel rel ON sp.id = rel.project_id
    LEFT JOIN slide_project_deliverable spd ON sp.id = spd.project_id
WHERE 
    sc.name IN ($Curso)
    AND (rgs.name IN ($Estado) OR 'Todos' IN ($Estado))
    AND (spp.name IN ($Fase) OR 'Todas' IN ($Fase))
    AND (sp.funding_source IN ($FuenteFinanciamiento) OR 'Todas' IN ($FuenteFinanciamiento))
    AND sp.name ILIKE '%${BuscarProyecto}%'
GROUP BY 
    sp.id, sp.name, leader_part.name, rgs.name, spp.name, sp.funding_source, sp.total_amount_current_year, sp.create_date
ORDER BY 
    sp.id DESC;
```

---

## 4. Importación del Dashboard Oficial en Grafana

El repositorio contiene el archivo JSON completo y preconfigurado en:
[`context/dashboards/grafana_modulo_proyectos.json`](file:///home/cfuentesdev/Documentos/cenipa/context/dashboards/grafana_modulo_proyectos.json)

### Pasos para Importar:
1. Acceder a la interfaz web de Grafana.
2. Ir a **Dashboards** > **New** > **Import**.
3. Copiar el contenido de `grafana_modulo_proyectos.json` y pegarlo en el cuadro de texto **"Import via panel json"**.
4. Hacer clic en **Load**.
5. Seleccionar la fuente de datos PostgreSQL conectada a la base de datos de Odoo CENIPA.
6. Hacer clic en **Import**.

---

## 5. Documentos Relacionados
- [Especificación Técnica: Plantilla Oficial y Formato Base de Proyectos](project_template_specification.md)
- [Guía Técnica: Paneles y Gráficos del Diplomado en Grafana](grafana_diplomado_dashboard_guide.md)
- [Índice General de Documentación](index.md)

