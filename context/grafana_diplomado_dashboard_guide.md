# Guía Técnica: Generación de Gráficos del Diplomado en Grafana (Odoo CENIPA)

## Visión General
Esta guía documenta la arquitectura, consultas SQL optimizadas (PostgreSQL) con soporte completo para variables de Grafana (`$Curso`, `$Estado`, `$FiltroEdad`, `${participante}`, `${cedula}`) y modelos JSON para generar los dos paneles estadísticos oficiales del **"Diplomado de la Pesca y Acuicultura para Jóvenes"**:
1. **Cantidad de Estudiantes por Fase:** Gráfico de barras por fase y estado (*Inactivo*, *En Proceso*, *Terminado*) en Fase 1, Fase 2 y Fase EPS.
2. **Estudiantes a Nivel Nacional:** Gráfico de barras horizontales con la distribución territorial por estados de Venezuela.

---

## 1. Variables de Plantilla en Grafana (Dashboard Templating)

Para que los filtros funcionen de forma interactiva en la parte superior del dashboard:

| Variable | Tipo | Query / Definición | Valor por Defecto |
| :--- | :--- | :--- | :--- |
| **`$Curso`** | Query | `SELECT name FROM slide_channel WHERE active = true ORDER BY name;` | `Diplomado de la Pesca y Acuicultura para Jóvenes` |
| **`$Estado`** | Query | `SELECT 'Todos' AS __text, 'Todos' AS __value UNION ALL SELECT name, name FROM res_country_state WHERE country_id = (SELECT id FROM res_country WHERE code = 'VE') ORDER BY __text;` | `Todos` |
| **`$FiltroEdad`** | Custom | `Todos, Menores de 35, Mayores de 35` | `Todos` |
| **`$participante`** | Text box | Texto libre para filtrar por nombre | *(Vacío)* |
| **`$cedula`** | Text box | Texto libre para filtrar por cédula | *(Vacío)* |

---

## 2. Panel 1: "CANTIDAD DE ESTUDIANTES POR FASE"

### Variante A: Formato Lineal / Cascada (9 Categorías - Idéntico a la Imagen)
Devuelve cada combinación de Fase y Estado como una barra individual en el orden exacto:

```sql
WITH conteos AS (
    SELECT
        -- Lógicas para Fase 1
        COUNT(DISTINCT CASE WHEN stats.total_fase_1 > 0 AND stats.completadas_fase_1 = stats.total_fase_1 THEN rp.id END) AS f1_terminados,
        COUNT(DISTINCT CASE WHEN stats.total_fase_1 > 0 AND stats.completadas_fase_1 > 0 AND stats.completadas_fase_1 < stats.total_fase_1 THEN rp.id END) AS f1_proceso,
        COUNT(DISTINCT CASE WHEN stats.total_fase_1 > 0 AND stats.completadas_fase_1 = 0 THEN rp.id END) AS f1_inactivos,

        -- Lógicas para Fase 2
        COUNT(DISTINCT CASE WHEN stats.total_fase_2 > 0 AND stats.completadas_fase_2 = stats.total_fase_2 THEN rp.id END) AS f2_terminados,
        COUNT(DISTINCT CASE WHEN stats.total_fase_2 > 0 AND stats.completadas_fase_2 > 0 AND stats.completadas_fase_2 < stats.total_fase_2 THEN rp.id END) AS f2_proceso,
        COUNT(DISTINCT CASE WHEN stats.total_fase_2 > 0 AND stats.completadas_fase_2 = 0 THEN rp.id END) AS f2_inactivos,

        -- Lógicas para Fase EPS
        COUNT(DISTINCT CASE WHEN stats.total_feps > 0 AND stats.completadas_feps = stats.total_feps THEN rp.id END) AS feps_terminados,
        COUNT(DISTINCT CASE WHEN stats.total_feps > 0 AND stats.completadas_feps > 0 AND stats.completadas_feps < stats.total_feps THEN rp.id END) AS feps_proceso,
        COUNT(DISTINCT CASE WHEN stats.total_feps > 0 AND stats.completadas_feps = 0 THEN rp.id END) AS feps_inactivos

    FROM
        slide_channel_partner scp
        INNER JOIN slide_channel sc ON scp.channel_id = sc.id
        INNER JOIN res_partner rp ON scp.partner_id = rp.id
        LEFT JOIN res_users ru ON rp.id = ru.partner_id
        LEFT JOIN res_country_state rgs ON ru.custom_state_id = rgs.id
        
        LEFT JOIN LATERAL (
            SELECT 
                (SELECT COUNT(id)::numeric FROM slide_slide WHERE channel_id = sc.id AND name IN ('FI - Clase 1', 'FI - Clase 2', 'FI - Clase 3') AND active = true AND is_published = true) AS total_fase_1,
                (SELECT COUNT(ssp.id)::numeric FROM slide_slide_partner ssp INNER JOIN slide_slide ss ON ssp.slide_id = ss.id WHERE ssp.partner_id = scp.partner_id AND ssp.channel_id = sc.id AND ssp.completed = true AND ss.name IN ('FI - Clase 1', 'FI - Clase 2', 'FI - Clase 3') AND ss.active = true) AS completadas_fase_1,

                (SELECT COUNT(id)::numeric FROM slide_slide WHERE channel_id = sc.id AND name IN ('FII - Clase 1', 'FII - Clase 2', 'FII - Clase 3', 'FII - Clase 4', 'FII - Clase 5', 'FII - Clase 5.1') AND active = true AND is_published = true) AS total_fase_2,
                (SELECT COUNT(ssp.id)::numeric FROM slide_slide_partner ssp INNER JOIN slide_slide ss ON ssp.slide_id = ss.id WHERE ssp.partner_id = scp.partner_id AND ssp.channel_id = sc.id AND ssp.completed = true AND ss.name IN ('FII - Clase 1', 'FII - Clase 2', 'FII - Clase 3', 'FII - Clase 4', 'FII - Clase 5', 'FII - Clase 5.1') AND ss.active = true) AS completadas_fase_2,

                (SELECT COUNT(id)::numeric FROM slide_slide WHERE channel_id = sc.id AND name IN ('FEPS - Clase 1', 'FEPS - Clase 2', 'FEPS - Clase 3', 'FEPS - Clase 4', 'FEPS - Clase 5', 'FEPS - Clase 6', 'FEPS - Clase 7') AND active = true AND is_published = true) AS total_feps,
                (SELECT COUNT(ssp.id)::numeric FROM slide_slide_partner ssp INNER JOIN slide_slide ss ON ssp.slide_id = ss.id WHERE ssp.partner_id = scp.partner_id AND ssp.channel_id = sc.id AND ssp.completed = true AND ss.name IN ('FEPS - Clase 1', 'FEPS - Clase 2', 'FEPS - Clase 3', 'FEPS - Clase 4', 'FEPS - Clase 5', 'FEPS - Clase 6', 'FEPS - Clase 7') AND ss.active = true) AS completadas_feps
        ) stats ON true
        
    WHERE
        sc.name IN ($Curso)
        AND (rgs.name IN ($Estado) OR 'Todos' IN ($Estado))
        AND (
            '${FiltroEdad:raw}' = 'Todos'         
            OR ('${FiltroEdad:raw}' = 'Mayores de 35' AND EXTRACT(YEAR FROM age(CURRENT_DATE, ru.custom_dob)) > 35)         
            OR ('${FiltroEdad:raw}' = 'Menores de 35' AND EXTRACT(YEAR FROM age(CURRENT_DATE, ru.custom_dob)) <= 35)     
        )
        AND rp.name ILIKE '%${participante}%'
        AND COALESCE(REGEXP_REPLACE(rp.vat, '\D', '', 'g'), '') ILIKE '%' || REGEXP_REPLACE('${cedula}', '\D', '', 'g') || '%'
        AND ru.active = true
        AND rp.active = true
)
SELECT 'FASE 1 INACTIVO' AS "Fase y Estado", f1_inactivos AS "Cantidad", 1 AS orden FROM conteos
UNION ALL SELECT 'FASE 1 EN PROCESO', f1_proceso, 2 FROM conteos
UNION ALL SELECT 'FASE 1 TERMINADO', f1_terminados, 3 FROM conteos
UNION ALL SELECT 'FASE 2 INACTIVO', f2_inactivos, 4 FROM conteos
UNION ALL SELECT 'FASE 2 EN PROCESO', f2_proceso, 5 FROM conteos
UNION ALL SELECT 'FASE 2 TERMINADO', f2_terminados, 6 FROM conteos
UNION ALL SELECT 'FASE EPS INACTIVO', feps_inactivos, 7 FROM conteos
UNION ALL SELECT 'FASE EPS EN PROCESO', feps_proceso, 8 FROM conteos
UNION ALL SELECT 'FASE EPS TERMINADO', feps_terminados, 9 FROM conteos
ORDER BY orden;
```

### Variante B: Formato de Columnas Agrupadas (Fases vs Estados)
```sql
-- Última parte de la consulta:
SELECT 'Fase 1' AS "Fases", f1_inactivos AS "Inactivos", f1_proceso AS "En Proceso", f1_terminados AS "Terminados" FROM conteos
UNION ALL
SELECT 'Fase 2' AS "Fases", f2_inactivos AS "Inactivos", f2_proceso AS "En Proceso", f2_terminados AS "Terminados" FROM conteos
UNION ALL
SELECT 'Fase EPS' AS "Fases", feps_inactivos AS "Inactivos", feps_proceso AS "En Proceso", feps_terminados AS "Terminados" FROM conteos;
```

---

## 3. Panel 2: "Estudiantes a nivel Nacional"

### Consulta SQL (PostgreSQL con Variables de Grafana)
```sql
SELECT 
    COALESCE(UPPER(rgs.name), 'SIN ESTADO ASIGNADO') AS "Estado",
    COUNT(DISTINCT rp.id) AS "Cantidad de Estudiantes"
FROM
    slide_channel_partner scp
    INNER JOIN slide_channel sc ON scp.channel_id = sc.id
    INNER JOIN res_partner rp ON scp.partner_id = rp.id
    LEFT JOIN res_users ru ON rp.id = ru.partner_id
    LEFT JOIN res_country_state rgs ON ru.custom_state_id = rgs.id
WHERE
    sc.name IN ($Curso)
    AND (rgs.name IN ($Estado) OR 'Todos' IN ($Estado))
    AND (
        '${FiltroEdad:raw}' = 'Todos'         
        OR ('${FiltroEdad:raw}' = 'Mayores de 35' AND EXTRACT(YEAR FROM age(CURRENT_DATE, ru.custom_dob)) > 35)         
        OR ('${FiltroEdad:raw}' = 'Menores de 35' AND EXTRACT(YEAR FROM age(CURRENT_DATE, ru.custom_dob)) <= 35)     
    )
    AND rp.name ILIKE '%${participante}%'
    AND COALESCE(REGEXP_REPLACE(rp.vat, '\D', '', 'g'), '') ILIKE '%' || REGEXP_REPLACE('${cedula}', '\D', '', 'g') || '%'
    AND ru.active = true
    AND rp.active = true
GROUP BY rgs.name
ORDER BY "Estado" DESC;
```

---

## 4. Configuración Visual en Grafana

### Para el Panel 1 (Fases):
- **Panel Type:** `Bar chart`
- **Orientation:** `Vertical`
- **X Tick Label Rotation:** `-45`
- **Show value:** `Always`
- **Color Overrides por Barra:**
  - `FASE 1 INACTIVO`: `#48cae4`
  - `FASE 1 EN PROCESO`: `#0096c7`
  - `FASE 1 TERMINADO`: `#023e8a`
  - `FASE 2 INACTIVO`: `#ffb703`
  - `FASE 2 EN PROCESO`: `#fb8500`
  - `FASE 2 TERMINADO`: `#d95f02`
  - `FASE EPS INACTIVO`: `#a7c957`
  - `FASE EPS EN PROCESO`: `#6a994e`
  - `FASE EPS TERMINADO`: `#386641`

### Para el Panel 2 (Nacional):
- **Panel Type:** `Bar chart`
- **Orientation:** `Horizontal`
- **X-Axis:** `Cantidad de Estudiantes`
- **Y-Axis:** `Estado`
- **Show value:** `Always`
- **Color mode:** `By value` / `Palette Classic`
- **Bar Width:** `0.85`

---

## 5. Documentos Relacionados
- [Guía Técnica: Gráficos y Dashboard del Módulo de Proyectos en Grafana](grafana_proyectos_dashboard_guide.md)
- [Índice General de Documentación](index.md)

