# Consulta de Diagnóstico y Corrección: Quizzes Asignados Posterior a la Visualización de Video

## Descripción del Problema
Cuando una lección de video en Odoo eLearning (`slide.slide`) es creada **sin preguntas de quiz** (`slide.question_ids` vacío), los participantes que la visualizaban por al menos 15 segundos quedaban con el registro `slide.slide.partner` marcado como `completed = True`.

Si posteriormente se asignó un **Quiz** (preguntas) a esa lección, el usuario figuraba como lección completada pero **sin calificación** (`slide.quiz.grade` inexistente) y sin haber realizado los intentos correspondientes (`slide.quiz.attempt`).

---

## 1. Consulta en Odoo Python ORM (Odoo Shell / Acciones de Servidor)

### Diagnóstico (Identificar Participantes Afectados)
```python
# 1. Lecciones que actualmente poseen un Quiz
slides_with_quiz = env['slide.slide'].search([('question_ids', '!=', False)])

# 2. Registros de participantes marcados como completados en esas lecciones
completed_records = env['slide.slide.partner'].search([
    ('slide_id', 'in', slides_with_quiz.ids),
    ('completed', '=', True)
])

# 3. Filtrar aquellos participantes que NO tienen ni intento ni nota registrada
affected_sp = []
for sp in completed_records:
    has_attempt = env['slide.quiz.attempt'].search_count([
        ('slide_id', '=', sp.slide_id.id),
        ('partner_id', '=', sp.partner_id.id)
    ]) > 0
    
    has_grade = env['slide.quiz.grade'].search_count([
        ('slide_id', '=', sp.slide_id.id),
        ('partner_id', '=', sp.partner_id.id)
    ]) > 0
    
    if not has_attempt and not has_grade:
        affected_sp.append(sp)

print(f"Total de registros afectados: {len(affected_sp)}")
for sp in affected_sp:
    print(f"Usuario: {sp.partner_id.name} (ID: {sp.partner_id.id}) | Diapositiva: {sp.slide_id.name} (ID: {sp.slide_id.id})")
```

### Corrección (Resetear `completed = False`)
```python
# Desmarcar completed para que el portal permita al usuario presentar su quiz
for sp in affected_sp:
    sp.sudo().write({'completed': False})

env.cr.commit()
print("Registros reseteados exitosamente.")
```

---

## 2. Consulta en SQL Directo (PostgreSQL / psql / DBeaver)

### Diagnóstico (Buscar Afectados)
```sql
SELECT 
    ssp.id AS slide_partner_id,
    ssp.partner_id,
    rp.name AS partner_name,
    ssp.slide_id,
    ss.name AS slide_name
FROM slide_slide_partner ssp
JOIN slide_slide ss ON ss.id = ssp.slide_id
JOIN res_partner rp ON rp.id = ssp.partner_id
WHERE ssp.completed = TRUE
  -- La diapositiva tiene al menos 1 pregunta (quiz asignado)
  AND EXISTS (
      SELECT 1 
      FROM slide_question sq 
      WHERE sq.slide_id = ss.id
  )
  -- El usuario no tiene ningún intento registrado
  AND NOT EXISTS (
      SELECT 1 
      FROM slide_quiz_attempt sqa 
      WHERE sqa.slide_id = ssp.slide_id 
        AND sqa.partner_id = ssp.partner_id
  )
  -- Tampoco tiene una nota calculada
  AND NOT EXISTS (
      SELECT 1 
      FROM slide_quiz_grade sqg 
      WHERE sqg.slide_id = ssp.slide_id 
        AND sqg.partner_id = ssp.partner_id
  );
```

### Corrección en SQL Directo
```sql
UPDATE slide_slide_partner ssp
SET completed = FALSE
FROM slide_slide ss
WHERE ss.id = ssp.slide_id
  AND ssp.completed = TRUE
  AND EXISTS (
      SELECT 1 
      FROM slide_question sq 
      WHERE sq.slide_id = ss.id
  )
  AND NOT EXISTS (
      SELECT 1 
      FROM slide_quiz_attempt sqa 
      WHERE sqa.slide_id = ssp.slide_id 
        AND sqa.partner_id = ssp.partner_id
  )
  AND NOT EXISTS (
      SELECT 1 
      FROM slide_quiz_grade sqg 
      WHERE sqg.slide_id = ssp.slide_id 
        AND sqg.partner_id = ssp.partner_id
  );
```

---

## Solución Preventiva en Código

En el módulo [`custom_quiz_elearning`](file:///home/cfuentesdev/Documents/cenipa/addons/custom_quiz_elearning/controllers/main.py#L266-L272) (commit `a0d16f3`), se añadió la validación preventiva en el controlador que procesa el tiempo de visualización del video:

```python
if total_time >= 15:
    # Solo marcamos como completado automáticamente si la lección NO tiene quiz
    if not slide.question_ids:
        slide_partner.write({'completed': True})
```

---

## 3. Consulta de Reporte Completo para Grafana / SQL (Todos los Inscritos)

### Problema en la Consulta Original
La consulta original realizaba `FROM slide_quiz_grade sqg JOIN res_partner rp`. Esto provocaba que solo aparecieran los participantes que **ya tenían al menos un quiz calificado**. Los participantes inscritos que no han realizado ningún quiz (o sin calificación) quedaban totalmente omitidos.

### Consulta SQL Definitiva (100% Compatible con las Variables del Dashboard)

Esta versión integra la estructura exacta de variables utilizada en los otros paneles del dashboard (`$Curso`, `$Estado`, `${FiltroEdad:raw}`, `${participante}`, `${cedula}`), manteniendo la unión CTE (`course_participants`) y la escala sobre 20 puntos:

```sql
WITH course_participants AS (
    -- 1. Miembros formales inscritos en el curso
    SELECT DISTINCT channel_id, partner_id 
    FROM slide_channel_partner
    
    UNION
    
    -- 2. Participantes que han visto lecciones o videos del curso
    SELECT DISTINCT ss.channel_id, ssp.partner_id
    FROM slide_slide_partner ssp
    JOIN slide_slide ss ON ssp.slide_id = ss.id
)
SELECT 
    sc.name AS "Curso",
    rp.name AS "Estudiante",
    COALESCE(rp.vat, 'Sin Cédula') AS "Cedula",
    COALESCE(NULLIF(rp.mobile, ''), NULLIF(rp.phone, ''), 'Sin Teléfono') AS "Telefono",
    COALESCE(rgs.name, 'Sin Estado') AS "Estado",
    
    -- Promedio Real sobre 20 puntos por Quiz presentado
    ROUND(COALESCE(AVG(sqg.grade), 0)::numeric, 2) AS "Promedio",
    
    -- Avance Quizzes: Quizzes Presentados / Total Quizzes Publicados en el Curso
    COUNT(DISTINCT sqg.id)::text || '/' || COALESCE((
        SELECT COUNT(DISTINCT ss_q.id)
        FROM slide_slide ss_q 
        JOIN slide_question sq ON sq.slide_id = ss_q.id
        WHERE ss_q.channel_id = sc.id AND ss_q.is_published = true AND ss_q.active = true
    ), 0)::text AS "Avance Quizzes"

FROM 
    course_participants cp
JOIN 
    slide_channel sc ON cp.channel_id = sc.id
JOIN 
    res_partner rp ON cp.partner_id = rp.id
LEFT JOIN 
    res_users ru ON ru.partner_id = rp.id
LEFT JOIN 
    res_country_state rgs ON ru.custom_state_id = rgs.id
LEFT JOIN 
    slide_quiz_grade sqg ON sqg.partner_id = cp.partner_id 
                         AND sqg.channel_id = cp.channel_id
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
    AND (ru.active IS NULL OR ru.active = true)
    AND rp.active = true
GROUP BY 
    sc.id, sc.name, cp.partner_id, rp.name, rp.vat, rp.phone, rp.mobile, rgs.name
ORDER BY 
    "Promedio" DESC, rp.name ASC
LIMIT 500;
```

### Consulta Corregida para Gráfico de Barras (Top 3 por Estado)

Esta versión corrige los problemas de falta de estudiantes (como DAVID ALCOCER), integra la unión `course_participants`, añade el filtro `${FiltroEdad:raw}`, usa el campo de estado de portal `ru.custom_state_id` y formatea la salida para el gráfico de barras (`Candidato` vs `Promedio`):

```sql
WITH course_participants AS (
    -- 1. Miembros formales inscritos en el curso
    SELECT DISTINCT channel_id, partner_id 
    FROM slide_channel_partner
    
    UNION
    
    -- 2. Participantes que han visto lecciones o videos del curso
    SELECT DISTINCT ss.channel_id, ssp.partner_id
    FROM slide_slide_partner ssp
    JOIN slide_slide ss ON ssp.slide_id = ss.id
),
CalculoPromedios AS (
    SELECT 
        sc.name AS "Curso",
        rp.name AS "Estudiante",
        rp.vat AS "Cedula",
        COALESCE(NULLIF(rp.mobile, ''), NULLIF(rp.phone, ''), 'Sin Teléfono') AS "Telefono",
        COALESCE(rgs.name, 'Sin Estado') AS "Estado",
        
        -- Promedio Real por Quiz presentado (Escala 0 a 20 pts)
        ROUND(COALESCE(AVG(sqg.grade), 0)::numeric, 2) AS "Promedio",
        
        -- Avance Quizzes
        COUNT(DISTINCT sqg.id)::text || '/' || COALESCE((
            SELECT COUNT(DISTINCT ss_q.id)
            FROM slide_slide ss_q 
            JOIN slide_question sq ON sq.slide_id = ss_q.id
            WHERE ss_q.channel_id = sc.id AND ss_q.is_published = true AND ss_q.active = true
        ), 0)::text AS "Avance Quizzes"

    FROM 
        course_participants cp
    JOIN 
        slide_channel sc ON cp.channel_id = sc.id
    JOIN 
        res_partner rp ON cp.partner_id = rp.id
    LEFT JOIN 
        res_users ru ON ru.partner_id = rp.id
    LEFT JOIN 
        res_country_state rgs ON ru.custom_state_id = rgs.id
    LEFT JOIN 
        slide_quiz_grade sqg ON sqg.partner_id = cp.partner_id 
                             AND sqg.channel_id = cp.channel_id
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
        AND (ru.active IS NULL OR ru.active = true)
        AND rp.active = true
    GROUP BY 
        sc.id, sc.name, cp.partner_id, rp.name, rp.vat, rp.phone, rp.mobile, rgs.name
),
Clasificacion AS (
    SELECT 
        *,
        ROW_NUMBER() OVER(PARTITION BY "Estado" ORDER BY "Promedio" DESC, "Estudiante" ASC) AS ranking
    FROM 
        CalculoPromedios
)
SELECT 
    -- Etiqueta para el Eje X (ej: "EDO. DELTA AMAC - #1: Luis Daniel Diaz Abreu")
    "Estado" || ' - #' || ranking || ': ' || "Estudiante" AS "Candidato",
    
    -- Tamaño de la barra
    "Promedio"
FROM 
    Clasificacion
WHERE 
    ranking <= 3 
ORDER BY 
    "Promedio" DESC,
    "Estado" ASC;
```

---
[Volver al Índice](index.md)












## 4. Consultas de Diagnóstico Individual (Caso DAVID ALCOCER)

Para auditar y rastrear exactamente por qué un participante específico (como `DAVID ALCOCER`, `agrorinocaroni@gmail.com`, Cédula `25003622`) no coincide en una consulta específica:

### Paso 1: Consultar Datos Básicos de Ficha (`res_partner` / `res_users`)
```sql
SELECT 
    rp.id AS partner_id,
    rp.name AS partner_name,
    rp.email,
    rp.vat,
    rp.state_id,
    rgs.name AS state_name,
    ru.id AS user_id,
    ru.login
FROM res_partner rp
LEFT JOIN res_users ru ON ru.partner_id = rp.id
LEFT JOIN res_country_state rgs ON rp.state_id = rgs.id
WHERE rp.name ILIKE '%ALCOCER%' 
   OR rp.email ILIKE '%agrorinocaroni%' 
   OR rp.vat ILIKE '%25003622%';
```

### Paso 2: Consultar Cursos e Inscripciones Reales (`slide_channel`)
```sql
SELECT DISTINCT
    sc.id AS channel_id,
    sc.name AS channel_name,
    sc.is_published
FROM slide_slide_partner ssp
JOIN slide_channel sc ON ssp.channel_id = sc.id
JOIN res_partner rp ON ssp.partner_id = rp.id
WHERE rp.name ILIKE '%ALCOCER%' OR rp.email ILIKE '%agrorinocaroni%';
```

---
[Volver al Índice](index.md)





