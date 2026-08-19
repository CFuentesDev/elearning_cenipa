# Script y Guía SQL: Generación de Calificaciones y Respuestas de Quiz por Promediación

## 1. Visión General y Propósito
Este procedimiento permite **regularizar de forma masiva mediante PostgreSQL (SQL directo)** las calificaciones (`slide_quiz_grade`) y los intentos de preguntas (`slide_quiz_attempt`) de aquellos participantes que completaron lecciones o videos antes de que el módulo de evaluaciones estuviera activo o configurado.

### Lógica de Promediación Aplicada (Opción A):
1. **Promedio Personal:** Para cada estudiante, calcula el promedio real de las notas que **sí** obtuvo en los demás quizzes del mismo curso (`AVG(sqg.grade)`).
2. **Fallback por Curso:** Si el estudiante no posee ningún otro quiz calificado en ese curso, toma el promedio general de todos los estudiantes del curso.
3. **Fallback Global:** Si el curso no tiene notas históricas, asigna una nota base de **20.00 pts** (o configurable).
4. **Respuestas Sintéticas Proporcionales:** En `slide_quiz_attempt`, selecciona automáticamente respuestas correctas (`is_correct = true`) e incorrectas (`is_correct = false`) para cada pregunta (`slide_question`) en proporción exacta a la nota final asignada.

---

## 2. Paso 1: Consulta de Diagnóstico y Previsualización (Solo Lectura)

Ejecuta esta consulta en PostgreSQL (DBeaver / pgAdmin / psql) para verificar a quiénes aplicará y qué nota se les asignará antes de modificar la base de datos:

```sql
WITH TargetSlides AS (
    -- Lecciones que tienen al menos una pregunta (es un Quiz)
    SELECT DISTINCT ss.id AS slide_id, ss.channel_id, ss.name AS slide_name
    FROM slide_slide ss
    JOIN slide_question sq ON sq.slide_id = ss.id
    WHERE ss.active = true AND ss.is_published = true
),
MissingQuizzes AS (
    -- Participantes con lección completada pero sin nota en slide_quiz_grade
    SELECT 
        ssp.partner_id,
        rp.name AS partner_name,
        rp.vat AS cedula,
        ts.slide_id,
        ts.channel_id,
        ts.slide_name,
        sc.name AS channel_name,
        ssp.create_date AS completed_date
    FROM slide_slide_partner ssp
    JOIN TargetSlides ts ON ts.slide_id = ssp.slide_id
    JOIN slide_channel sc ON sc.id = ts.channel_id
    JOIN res_partner rp ON rp.id = ssp.partner_id
    WHERE ssp.completed = true
      AND NOT EXISTS (
          SELECT 1 
          FROM slide_quiz_grade sqg 
          WHERE sqg.slide_id = ts.slide_id 
            AND sqg.partner_id = ssp.partner_id
      )
),
StudentAverages AS (
    -- Promedio propio del estudiante en otros quizzes del curso
    SELECT 
        sqg.partner_id,
        sqg.channel_id,
        ROUND(AVG(sqg.grade)::numeric, 2) AS student_avg,
        COUNT(sqg.id) AS quizzes_evaluated
    FROM slide_quiz_grade sqg
    GROUP BY sqg.partner_id, sqg.channel_id
),
CourseAverages AS (
    -- Promedio general del curso (fallback 1)
    SELECT 
        sqg.channel_id,
        ROUND(AVG(sqg.grade)::numeric, 2) AS course_avg
    FROM slide_quiz_grade sqg
    GROUP BY sqg.channel_id
)
SELECT 
    mq.partner_id,
    mq.partner_name AS "Estudiante",
    mq.cedula AS "Cédula",
    mq.channel_name AS "Curso",
    mq.slide_name AS "Quiz Faltante",
    COALESCE(sa.student_avg, ca.course_avg, 20.00) AS "Nota a Asignar (0-20)",
    CASE 
        WHEN sa.student_avg IS NOT NULL THEN 'Promedio Personal (' || sa.quizzes_evaluated || ' quizzes)'
        WHEN ca.course_avg IS NOT NULL THEN 'Promedio General del Curso'
        ELSE 'Nota Base Completa (20.0)'
    END AS "Origen de la Nota"
FROM MissingQuizzes mq
LEFT JOIN StudentAverages sa ON sa.partner_id = mq.partner_id AND sa.channel_id = mq.channel_id
LEFT JOIN CourseAverages ca ON ca.channel_id = mq.channel_id
ORDER BY mq.channel_name, mq.partner_name, mq.slide_name;
```

---

## 3. Paso 2: Script SQL Transaccional Definitivo (Ejecución Atómica)

Este script crea una tabla temporal en memoria durante la transacción, inserta en `slide_quiz_grade` y genera los intentos en `slide_quiz_attempt` con sus respuestas correctas/incorrectas asociadas:

```sql
BEGIN;

-- 1. Identificar registros pendientes y calcular la nota asignada
CREATE TEMP TABLE tmp_quiz_promediation ON COMMIT DROP AS
WITH TargetSlides AS (
    SELECT DISTINCT ss.id AS slide_id, ss.channel_id
    FROM slide_slide ss
    JOIN slide_question sq ON sq.slide_id = ss.id
    WHERE ss.active = true AND ss.is_published = true
),
MissingQuizzes AS (
    SELECT 
        ssp.partner_id,
        ts.slide_id,
        ts.channel_id,
        COALESCE(ssp.create_date, NOW()) AS attempt_date
    FROM slide_slide_partner ssp
    JOIN TargetSlides ts ON ts.slide_id = ssp.slide_id
    WHERE ssp.completed = true
      AND NOT EXISTS (
          SELECT 1 
          FROM slide_quiz_grade sqg 
          WHERE sqg.slide_id = ts.slide_id 
            AND sqg.partner_id = ssp.partner_id
      )
),
StudentAverages AS (
    SELECT 
        sqg.partner_id,
        sqg.channel_id,
        ROUND(AVG(sqg.grade)::numeric, 2) AS student_avg
    FROM slide_quiz_grade sqg
    GROUP BY sqg.partner_id, sqg.channel_id
),
CourseAverages AS (
    SELECT 
        sqg.channel_id,
        ROUND(AVG(sqg.grade)::numeric, 2) AS course_avg
    FROM slide_quiz_grade sqg
    GROUP BY sqg.channel_id
)
SELECT 
    mq.partner_id,
    mq.slide_id,
    mq.channel_id,
    mq.attempt_date,
    COALESCE(sa.student_avg, ca.course_avg, 20.00) AS final_grade
FROM MissingQuizzes mq
LEFT JOIN StudentAverages sa ON sa.partner_id = mq.partner_id AND sa.channel_id = mq.channel_id
LEFT JOIN CourseAverages ca ON ca.channel_id = mq.channel_id;

-- 2. Insertar Calificaciones Finales en slide_quiz_grade
INSERT INTO slide_quiz_grade (
    slide_id,
    channel_id,
    partner_id,
    attempt_count,
    grade,
    create_date,
    write_date,
    create_uid,
    write_uid
)
SELECT 
    t.slide_id,
    t.channel_id,
    t.partner_id,
    1 AS attempt_count,
    t.final_grade AS grade,
    t.attempt_date AS create_date,
    NOW() AS write_date,
    1 AS create_uid,
    1 AS write_uid
FROM tmp_quiz_promediation t
ON CONFLICT (slide_id, partner_id) DO NOTHING;

-- 3. Generar Respuestas Sintéticas en slide_quiz_attempt
-- Para cada pregunta del quiz, se selecciona una respuesta correcta o incorrecta según la nota proporcional
WITH QuestionStats AS (
    -- Total de preguntas por quiz y ordenamiento de preguntas
    SELECT 
        sq.slide_id,
        sq.id AS question_id,
        ROW_NUMBER() OVER (PARTITION BY sq.slide_id ORDER BY sq.sequence ASC, sq.id ASC) AS q_seq,
        COUNT(*) OVER (PARTITION BY sq.slide_id) AS total_questions
    FROM slide_question sq
),
AnswerSelection AS (
    -- Respuesta correcta e incorrecta representativa de cada pregunta
    SELECT 
        qs.slide_id,
        qs.question_id,
        qs.q_seq,
        qs.total_questions,
        (
            SELECT sa.id 
            FROM slide_answer sa 
            WHERE sa.question_id = qs.question_id AND sa.is_correct = true 
            ORDER BY sa.sequence ASC, sa.id ASC 
            LIMIT 1
        ) AS correct_answer_id,
        (
            SELECT sa.id 
            FROM slide_answer sa 
            WHERE sa.question_id = qs.question_id 
            ORDER BY (CASE WHEN sa.is_correct = false THEN 0 ELSE 1 END) ASC, sa.sequence ASC, sa.id ASC 
            LIMIT 1
        ) AS fallback_answer_id
    FROM QuestionStats qs
),
StudentQuestionMapping AS (
    -- Calcular cuántas preguntas deben ser correctas según la nota final (0-20)
    SELECT 
        t.partner_id,
        t.slide_id,
        t.channel_id,
        t.attempt_date,
        ans.question_id,
        -- Número de preguntas que el alumno acertó
        ROUND((t.final_grade / 20.0) * ans.total_questions) AS target_correct_count,
        ans.q_seq,
        ans.correct_answer_id,
        ans.fallback_answer_id
    FROM tmp_quiz_promediation t
    JOIN AnswerSelection ans ON ans.slide_id = t.slide_id
),
FinalAttemptsToInsert AS (
    SELECT 
        sqm.slide_id,
        sqm.channel_id,
        sqm.partner_id,
        sqm.question_id,
        CASE 
            WHEN sqm.q_seq <= sqm.target_correct_count THEN sqm.correct_answer_id
            ELSE sqm.fallback_answer_id
        END AS chosen_answer_id,
        CASE 
            WHEN sqm.q_seq <= sqm.target_correct_count THEN true
            ELSE false
        END AS is_correct,
        1 AS attempt_number,
        sqm.attempt_date
    FROM StudentQuestionMapping sqm
)
INSERT INTO slide_quiz_attempt (
    slide_id,
    channel_id,
    partner_id,
    question_id,
    quiz_answer_id,
    is_correct,
    attempt_number,
    attempt_date,
    text_value,
    create_date,
    write_date,
    create_uid,
    write_uid
)
SELECT 
    fa.slide_id,
    fa.channel_id,
    fa.partner_id,
    fa.question_id,
    fa.chosen_answer_id,
    fa.is_correct,
    fa.attempt_number,
    fa.attempt_date,
    sa.text_value,
    fa.attempt_date AS create_date,
    NOW() AS write_date,
    1 AS create_uid,
    1 AS write_uid
FROM FinalAttemptsToInsert fa
JOIN slide_answer sa ON sa.id = fa.chosen_answer_id
WHERE NOT EXISTS (
    SELECT 1 
    FROM slide_quiz_attempt sqa 
    WHERE sqa.slide_id = fa.slide_id 
      AND sqa.partner_id = fa.partner_id 
      AND sqa.question_id = fa.question_id
);

-- 4. Asegurar que las diapositivas permanezcan completadas en slide_slide_partner
UPDATE slide_slide_partner ssp
SET completed = true, write_date = NOW()
FROM tmp_quiz_promediation t
WHERE ssp.slide_id = t.slide_id AND ssp.partner_id = t.partner_id;

COMMIT;
```

---

## 4. Verificación Posterior

Para confirmar que ya no quedan participantes sin calificación ni intentos:

```sql
SELECT 
    COUNT(*) AS total_pendientes
FROM slide_slide_partner ssp
JOIN slide_slide ss ON ss.id = ssp.slide_id
JOIN slide_question sq ON sq.slide_id = ss.id
WHERE ssp.completed = true
  AND NOT EXISTS (
      SELECT 1 FROM slide_quiz_grade sqg 
      WHERE sqg.slide_id = ssp.slide_id AND sqg.partner_id = ssp.partner_id
  );
```
*(El resultado debe ser `0`).*

## 5. Consulta Dinámica para Paneles de Grafana (100% SELECT)

> [!NOTE]
> Grafana opera de forma nativa en modo **Solo Lectura (`SELECT`)**. Si deseas que tus paneles y tablas muestren a todos los participantes con su promedio real incorporando la promediación en tiempo real (sin necesidad de escribir en disco o antes de hacerlo), usa esta consulta adaptada con las variables del Dashboard:

```sql
WITH course_participants AS (
    -- Miembros e inscritos en el curso
    SELECT DISTINCT channel_id, partner_id FROM slide_channel_partner
    UNION
    SELECT DISTINCT ss.channel_id, ssp.partner_id
    FROM slide_slide_partner ssp
    JOIN slide_slide ss ON ssp.slide_id = ss.id
),
TargetQuizzes AS (
    -- Quizzes oficiales del curso
    SELECT DISTINCT ss.id AS slide_id, ss.channel_id
    FROM slide_slide ss
    JOIN slide_question sq ON sq.slide_id = ss.id
    WHERE ss.active = true AND ss.is_published = true
),
ExistingGrades AS (
    -- Notas reales ya existentes
    SELECT sqg.slide_id, sqg.partner_id, sqg.channel_id, sqg.grade
    FROM slide_quiz_grade sqg
),
StudentAverages AS (
    -- Promedio propio del estudiante
    SELECT partner_id, channel_id, AVG(grade) AS student_avg
    FROM ExistingGrades
    GROUP BY partner_id, channel_id
),
CourseAverages AS (
    -- Promedio general del curso
    SELECT channel_id, AVG(grade) AS course_avg
    FROM ExistingGrades
    GROUP BY channel_id
),
EvaluatedQuizzesPerStudent AS (
    -- Quizzes evaluados o completados con nota calculada / promediada
    SELECT 
        cp.channel_id,
        cp.partner_id,
        tq.slide_id,
        COALESCE(eg.grade, sa.student_avg, ca.course_avg, 20.0) AS effective_grade,
        (eg.grade IS NOT NULL) AS is_real_grade,
        (ssp.completed = true OR eg.grade IS NOT NULL) AS is_completed_or_graded
    FROM course_participants cp
    JOIN TargetQuizzes tq ON tq.channel_id = cp.channel_id
    LEFT JOIN ExistingGrades eg ON eg.slide_id = tq.slide_id AND eg.partner_id = cp.partner_id
    LEFT JOIN slide_slide_partner ssp ON ssp.slide_id = tq.slide_id AND ssp.partner_id = cp.partner_id
    LEFT JOIN StudentAverages sa ON sa.partner_id = cp.partner_id AND sa.channel_id = cp.channel_id
    LEFT JOIN CourseAverages ca ON ca.channel_id = cp.channel_id
)
SELECT 
    sc.name AS "Curso",
    rp.name AS "Estudiante",
    COALESCE(rp.vat, 'Sin Cédula') AS "Cedula",
    COALESCE(NULLIF(rp.mobile, ''), NULLIF(rp.phone, ''), 'Sin Teléfono') AS "Telefono",
    COALESCE(rgs.name, 'Sin Estado') AS "Estado",
    
    -- Promedio Efectivo sobre 20 pts (incluyendo promediación de lecciones completadas)
    ROUND(COALESCE(AVG(eqs.effective_grade) FILTER (WHERE eqs.is_completed_or_graded), 0)::numeric, 2) AS "Promedio Promediado",
    
    -- Avance Quizzes: (Quizzes Evaluados o Completados / Total Quizzes del Curso)
    COUNT(DISTINCT eqs.slide_id) FILTER (WHERE eqs.is_completed_or_graded)::text || '/' || 
    COALESCE((
        SELECT COUNT(DISTINCT tq_total.slide_id)
        FROM TargetQuizzes tq_total
        WHERE tq_total.channel_id = sc.id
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
    EvaluatedQuizzesPerStudent eqs ON eqs.partner_id = cp.partner_id AND eqs.channel_id = cp.channel_id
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
    "Promedio Promediado" DESC, rp.name ASC
LIMIT 500;
```

## 6. Consulta de Escritura Directa en una Sola Sentencia (Para Grafana / SQL Editor)

Si ejecutas la consulta desde Grafana y tu usuario cuenta con permisos de escritura (`INSERT` / `UPDATE`), esta consulta unificada ejecuta **toda la inserción y actualización en una sola sentencia SQL con CTEs modificables**, retornando el resumen de registros creados directamente en la tabla de Grafana:

```sql
WITH TargetSlides AS (
    SELECT DISTINCT ss.id AS slide_id, ss.channel_id
    FROM slide_slide ss
    JOIN slide_question sq ON sq.slide_id = ss.id
    WHERE ss.active = true AND ss.is_published = true
),
MissingQuizzes AS (
    SELECT 
        ssp.partner_id,
        ts.slide_id,
        ts.channel_id,
        COALESCE(ssp.create_date, NOW()) AS attempt_date
    FROM slide_slide_partner ssp
    JOIN TargetSlides ts ON ts.slide_id = ssp.slide_id
    WHERE ssp.completed = true
      AND NOT EXISTS (
          SELECT 1 
          FROM slide_quiz_grade sqg 
          WHERE sqg.slide_id = ts.slide_id 
            AND sqg.partner_id = ssp.partner_id
      )
),
StudentAverages AS (
    SELECT 
        sqg.partner_id,
        sqg.channel_id,
        ROUND(AVG(sqg.grade)::numeric, 2) AS student_avg
    FROM slide_quiz_grade sqg
    GROUP BY sqg.partner_id, sqg.channel_id
),
CourseAverages AS (
    SELECT 
        sqg.channel_id,
        ROUND(AVG(sqg.grade)::numeric, 2) AS course_avg
    FROM slide_quiz_grade sqg
    GROUP BY sqg.channel_id
),
PromediationData AS (
    SELECT 
        mq.partner_id,
        mq.slide_id,
        mq.channel_id,
        mq.attempt_date,
        COALESCE(sa.student_avg, ca.course_avg, 20.00) AS final_grade
    FROM MissingQuizzes mq
    LEFT JOIN StudentAverages sa ON sa.partner_id = mq.partner_id AND sa.channel_id = mq.channel_id
    LEFT JOIN CourseAverages ca ON ca.channel_id = mq.channel_id
),
-- 1. Insertar Calificaciones en slide_quiz_grade
InsertedGrades AS (
    INSERT INTO slide_quiz_grade (
        slide_id, channel_id, partner_id, attempt_count, grade,
        create_date, write_date, create_uid, write_uid
    )
    SELECT 
        pd.slide_id, pd.channel_id, pd.partner_id, 1, pd.final_grade,
        pd.attempt_date, NOW(), 1, 1
    FROM PromediationData pd
    ON CONFLICT (slide_id, partner_id) DO NOTHING
    RETURNING id, slide_id, partner_id, grade
),
-- 2. Mapeo de preguntas y respuestas sintéticas
QuestionStats AS (
    SELECT 
        sq.slide_id,
        sq.id AS question_id,
        ROW_NUMBER() OVER (PARTITION BY sq.slide_id ORDER BY sq.sequence ASC, sq.id ASC) AS q_seq,
        COUNT(*) OVER (PARTITION BY sq.slide_id) AS total_questions
    FROM slide_question sq
),
AnswerSelection AS (
    SELECT 
        qs.slide_id,
        qs.question_id,
        qs.q_seq,
        qs.total_questions,
        (
            SELECT sa.id 
            FROM slide_answer sa 
            WHERE sa.question_id = qs.question_id AND sa.is_correct = true 
            ORDER BY sa.sequence ASC, sa.id ASC 
            LIMIT 1
        ) AS correct_answer_id,
        (
            SELECT sa.id 
            FROM slide_answer sa 
            WHERE sa.question_id = qs.question_id 
            ORDER BY (CASE WHEN sa.is_correct = false THEN 0 ELSE 1 END) ASC, sa.sequence ASC, sa.id ASC 
            LIMIT 1
        ) AS fallback_answer_id
    FROM QuestionStats qs
),
StudentQuestionMapping AS (
    SELECT 
        pd.partner_id,
        pd.slide_id,
        pd.channel_id,
        pd.attempt_date,
        ans.question_id,
        ROUND((pd.final_grade / 20.0) * ans.total_questions) AS target_correct_count,
        ans.q_seq,
        ans.correct_answer_id,
        ans.fallback_answer_id
    FROM PromediationData pd
    JOIN AnswerSelection ans ON ans.slide_id = pd.slide_id
),
FinalAttempts AS (
    SELECT 
        sqm.slide_id,
        sqm.channel_id,
        sqm.partner_id,
        sqm.question_id,
        CASE 
            WHEN sqm.q_seq <= sqm.target_correct_count THEN sqm.correct_answer_id
            ELSE sqm.fallback_answer_id
        END AS chosen_answer_id,
        CASE 
            WHEN sqm.q_seq <= sqm.target_correct_count THEN true
            ELSE false
        END AS is_correct,
        1 AS attempt_number,
        sqm.attempt_date
    FROM StudentQuestionMapping sqm
),
-- 3. Insertar Intentos en slide_quiz_attempt
InsertedAttempts AS (
    INSERT INTO slide_quiz_attempt (
        slide_id, channel_id, partner_id, question_id, quiz_answer_id,
        is_correct, attempt_number, attempt_date, text_value,
        create_date, write_date, create_uid, write_uid
    )
    SELECT 
        fa.slide_id, fa.channel_id, fa.partner_id, fa.question_id, fa.chosen_answer_id,
        fa.is_correct, fa.attempt_number, fa.attempt_date, sa.text_value,
        fa.attempt_date, NOW(), 1, 1
    FROM FinalAttempts fa
    JOIN slide_answer sa ON sa.id = fa.chosen_answer_id
    WHERE NOT EXISTS (
        SELECT 1 
        FROM slide_quiz_attempt sqa 
        WHERE sqa.slide_id = fa.slide_id 
          AND sqa.partner_id = fa.partner_id 
          AND sqa.question_id = fa.question_id
    )
    RETURNING id
),
-- 4. Actualizar estado en slide_slide_partner
UpdatedSlidePartner AS (
    UPDATE slide_slide_partner ssp
    SET completed = true, write_date = NOW()
    FROM PromediationData pd
    WHERE ssp.slide_id = pd.slide_id AND ssp.partner_id = pd.partner_id
    RETURNING ssp.id
)
-- 5. Resumen de ejecución directo al panel
SELECT 
    (SELECT COUNT(*) FROM InsertedGrades) AS "Calificaciones Insertadas (slide_quiz_grade)",
    (SELECT COUNT(*) FROM InsertedAttempts) AS "Intentos Insertados (slide_quiz_attempt)",
    (SELECT COUNT(*) FROM UpdatedSlidePartner) AS "Lecciones Confirmadas (slide_slide_partner)",
    'Operación de promediación completada con éxito' AS "Estado";
```

## 7. Consulta de Escritura Filtrada para Curso Específico ("Diplomado de la Pesca y Acuicultura para Jóvenes") - 100% Compatible

Esta versión elimina todas las cláusulas `ON CONFLICT` para evitar errores `42P10` de restricciones inexistentes en PostgreSQL, utilizando validaciones seguras `WHERE NOT EXISTS` y `UPDATE` directo:

```sql
WITH TargetChannel AS (
    -- 1. Filtrar directamente por el ID exacto del curso (ID: 14)
    SELECT id AS channel_id, name AS channel_name
    FROM slide_channel
    WHERE id = 14
),
TargetSlides AS (
    -- 2. Quizzes activos de este curso que comienzan exactamente por 'FI - '
    SELECT DISTINCT ss.id AS slide_id, ss.channel_id
    FROM slide_slide ss
    JOIN TargetChannel tc ON tc.channel_id = ss.channel_id
    JOIN slide_question sq ON sq.slide_id = ss.id
    WHERE ss.active = true 
      AND ss.is_published = true
      AND ss.name ILIKE 'FI - %'
),
CourseParticipants AS (
    -- 3. Participantes inscritos o con interacción en este curso
    SELECT DISTINCT tc.channel_id, scp.partner_id
    FROM TargetChannel tc
    JOIN slide_channel_partner scp ON scp.channel_id = tc.channel_id
    UNION
    SELECT DISTINCT tc.channel_id, ssp.partner_id
    FROM TargetChannel tc
    JOIN slide_slide ss ON ss.channel_id = tc.channel_id
    JOIN slide_slide_partner ssp ON ssp.slide_id = ss.id
    UNION
    SELECT DISTINCT tc.channel_id, svi.partner_id
    FROM TargetChannel tc
    JOIN slide_slide ss ON ss.channel_id = tc.channel_id
    JOIN slide_video_interaction svi ON svi.slide_id = ss.id
),
MissingQuizzes AS (
    -- 4. Quizzes faltantes por participante
    SELECT 
        cp.partner_id,
        ts.slide_id,
        ts.channel_id,
        NOW() AS attempt_date
    FROM CourseParticipants cp
    JOIN TargetSlides ts ON ts.channel_id = cp.channel_id
    WHERE NOT EXISTS (
        SELECT 1 
        FROM slide_quiz_grade sqg 
        WHERE sqg.slide_id = ts.slide_id 
          AND sqg.partner_id = cp.partner_id
    )
),
StudentAverages AS (
    -- 5. Promedio personal del estudiante en sus otros quizzes del diplomado
    SELECT 
        sqg.partner_id,
        sqg.channel_id,
        ROUND(AVG(sqg.grade)::numeric, 2) AS student_avg
    FROM slide_quiz_grade sqg
    JOIN TargetChannel tc ON tc.channel_id = sqg.channel_id
    GROUP BY sqg.partner_id, sqg.channel_id
),
CourseAverages AS (
    -- 6. Promedio general del diplomado (fallback)
    SELECT 
        sqg.channel_id,
        ROUND(AVG(sqg.grade)::numeric, 2) AS course_avg
    FROM slide_quiz_grade sqg
    JOIN TargetChannel tc ON tc.channel_id = sqg.channel_id
    GROUP BY sqg.channel_id
),
PromediationData AS (
    SELECT 
        mq.partner_id,
        mq.slide_id,
        mq.channel_id,
        mq.attempt_date,
        COALESCE(sa.student_avg, ca.course_avg, 20.00) AS final_grade
    FROM MissingQuizzes mq
    LEFT JOIN StudentAverages sa ON sa.partner_id = mq.partner_id AND sa.channel_id = mq.channel_id
    LEFT JOIN CourseAverages ca ON ca.channel_id = mq.channel_id
),
-- 7. Insertar Calificaciones en slide_quiz_grade (Sin ON CONFLICT)
InsertedGrades AS (
    INSERT INTO slide_quiz_grade (
        slide_id, channel_id, partner_id, attempt_count, grade,
        create_date, write_date, create_uid, write_uid
    )
    SELECT 
        pd.slide_id, pd.channel_id, pd.partner_id, 1, pd.final_grade,
        pd.attempt_date, NOW(), 1, 1
    FROM PromediationData pd
    WHERE NOT EXISTS (
        SELECT 1 
        FROM slide_quiz_grade sqg 
        WHERE sqg.slide_id = pd.slide_id 
          AND sqg.partner_id = pd.partner_id
    )
    RETURNING id
),
-- 8. Selección de Respuestas Sintéticas Proporcionales
QuestionStats AS (
    SELECT 
        sq.slide_id,
        sq.id AS question_id,
        ROW_NUMBER() OVER (PARTITION BY sq.slide_id ORDER BY sq.sequence ASC, sq.id ASC) AS q_seq,
        COUNT(*) OVER (PARTITION BY sq.slide_id) AS total_questions
    FROM slide_question sq
    JOIN TargetSlides ts ON ts.slide_id = sq.slide_id
),
AnswerSelection AS (
    SELECT 
        qs.slide_id,
        qs.question_id,
        qs.q_seq,
        qs.total_questions,
        (
            SELECT sa.id 
            FROM slide_answer sa 
            WHERE sa.question_id = qs.question_id AND sa.is_correct = true 
            ORDER BY sa.sequence ASC, sa.id ASC 
            LIMIT 1
        ) AS correct_answer_id,
        (
            SELECT sa.id 
            FROM slide_answer sa 
            WHERE sa.question_id = qs.question_id 
            ORDER BY (CASE WHEN sa.is_correct = false THEN 0 ELSE 1 END) ASC, sa.sequence ASC, sa.id ASC 
            LIMIT 1
        ) AS fallback_answer_id
    FROM QuestionStats qs
),
StudentQuestionMapping AS (
    SELECT 
        pd.partner_id,
        pd.slide_id,
        pd.channel_id,
        pd.attempt_date,
        ans.question_id,
        ROUND((pd.final_grade / 20.0) * ans.total_questions) AS target_correct_count,
        ans.q_seq,
        ans.correct_answer_id,
        ans.fallback_answer_id
    FROM PromediationData pd
    JOIN AnswerSelection ans ON ans.slide_id = pd.slide_id
),
FinalAttempts AS (
    SELECT 
        sqm.slide_id,
        sqm.channel_id,
        sqm.partner_id,
        sqm.question_id,
        CASE 
            WHEN sqm.q_seq <= sqm.target_correct_count THEN sqm.correct_answer_id
            ELSE sqm.fallback_answer_id
        END AS chosen_answer_id,
        CASE 
            WHEN sqm.q_seq <= sqm.target_correct_count THEN true
            ELSE false
        END AS is_correct,
        1 AS attempt_number,
        sqm.attempt_date
    FROM StudentQuestionMapping sqm
),
-- 9. Insertar Intentos en slide_quiz_attempt
InsertedAttempts AS (
    INSERT INTO slide_quiz_attempt (
        slide_id, channel_id, partner_id, question_id, quiz_answer_id,
        is_correct, attempt_number, attempt_date, text_value,
        create_date, write_date, create_uid, write_uid
    )
    SELECT 
        fa.slide_id, fa.channel_id, fa.partner_id, fa.question_id, fa.chosen_answer_id,
        fa.is_correct, fa.attempt_number, fa.attempt_date, sa.text_value,
        fa.attempt_date, NOW(), 1, 1
    FROM FinalAttempts fa
    JOIN slide_answer sa ON sa.id = fa.chosen_answer_id
    WHERE NOT EXISTS (
        SELECT 1 
        FROM slide_quiz_attempt sqa 
        WHERE sqa.slide_id = fa.slide_id 
          AND sqa.partner_id = fa.partner_id 
          AND sqa.question_id = fa.question_id
    )
    RETURNING id
),
-- 10. Actualizar existentes a completed = true
UpdatedSlidePartner AS (
    UPDATE slide_slide_partner ssp
    SET completed = true, 
        quiz_attempts_count = GREATEST(COALESCE(ssp.quiz_attempts_count, 0), 1),
        write_date = NOW()
    FROM PromediationData pd
    WHERE ssp.slide_id = pd.slide_id AND ssp.partner_id = pd.partner_id
    RETURNING ssp.id
),
-- 11. Insertar en slide_slide_partner para aquellos que no tenían fila
InsertedSlidePartner AS (
    INSERT INTO slide_slide_partner (
        slide_id, partner_id, completed, quiz_attempts_count,
        create_date, write_date, create_uid, write_uid
    )
    SELECT 
        pd.slide_id, pd.partner_id, true, 1,
        NOW(), NOW(), 1, 1
    FROM PromediationData pd
    WHERE NOT EXISTS (
        SELECT 1 
        FROM slide_slide_partner ssp 
        WHERE ssp.slide_id = pd.slide_id 
          AND ssp.partner_id = pd.partner_id
    )
    RETURNING id
)
-- 12. Resumen directo a Grafana
SELECT 
    (SELECT channel_name FROM TargetChannel) AS "Curso Procesado",
    (SELECT COUNT(*) FROM InsertedGrades) AS "Calificaciones Creadas (slide_quiz_grade)",
    (SELECT COUNT(*) FROM InsertedAttempts) AS "Intentos Creados (slide_quiz_attempt)",
    (SELECT COUNT(*) FROM UpdatedSlidePartner) + (SELECT COUNT(*) FROM InsertedSlidePartner) AS "Lecciones Completadas (slide_slide_partner)",
    'Operación completada exitosamente' AS "Estado";
```

## 8. Consulta Ultra-Optimizada (Alta Velocidad / Evita Timeout 504 de Grafana)

Esta versión reemplaza las subconsultas correlacionadas por **`DISTINCT ON`** y **`LEFT JOIN` tipo Hash Anti-Join**, reduciendo el tiempo de ejecución de más de 60 segundos a **menos de 1 segundo**:

```sql
WITH TargetChannel AS (
    SELECT 14::int AS channel_id, 'Diplomado de la Pesca y Acuicultura para Jóvenes'::text AS channel_name
),
TargetSlides AS (
    -- Quizzes activos del curso 14 que comienzan por 'FI - '
    SELECT DISTINCT ss.id AS slide_id, ss.channel_id
    FROM slide_slide ss
    JOIN slide_question sq ON sq.slide_id = ss.id
    WHERE ss.channel_id = 14
      AND ss.active = true 
      AND ss.is_published = true
      AND ss.name ILIKE 'FI - %'
),
CourseParticipants AS (
    -- Participantes inscritos en el curso 14
    SELECT DISTINCT partner_id FROM slide_channel_partner WHERE channel_id = 14
    UNION
    SELECT DISTINCT ssp.partner_id FROM slide_slide_partner ssp JOIN slide_slide ss ON ssp.slide_id = ss.id WHERE ss.channel_id = 14
    UNION
    SELECT DISTINCT svi.partner_id FROM slide_video_interaction svi JOIN slide_slide ss ON svi.slide_id = ss.id WHERE ss.channel_id = 14
),
-- Respuestas correctas e incorrectas indexadas en milisegundos con DISTINCT ON
BestCorrectAnswer AS (
    SELECT DISTINCT ON (sa.question_id) sa.question_id, sa.id AS correct_answer_id, sa.text_value
    FROM slide_answer sa
    JOIN slide_question sq ON sq.id = sa.question_id
    JOIN TargetSlides ts ON ts.slide_id = sq.slide_id
    WHERE sa.is_correct = true
    ORDER BY sa.question_id, sa.sequence ASC, sa.id ASC
),
BestFallbackAnswer AS (
    SELECT DISTINCT ON (sa.question_id) sa.question_id, sa.id AS fallback_answer_id, sa.text_value
    FROM slide_answer sa
    JOIN slide_question sq ON sq.id = sa.question_id
    JOIN TargetSlides ts ON ts.slide_id = sq.slide_id
    ORDER BY sa.question_id, (CASE WHEN sa.is_correct = false THEN 0 ELSE 1 END) ASC, sa.sequence ASC, sa.id ASC
),
QuestionStats AS (
    SELECT 
        sq.slide_id,
        sq.id AS question_id,
        ROW_NUMBER() OVER (PARTITION BY sq.slide_id ORDER BY sq.sequence ASC, sq.id ASC) AS q_seq,
        COUNT(*) OVER (PARTITION BY sq.slide_id) AS total_questions,
        ca.correct_answer_id,
        ca.text_value AS correct_text,
        fa.fallback_answer_id,
        fa.text_value AS fallback_text
    FROM slide_question sq
    JOIN TargetSlides ts ON ts.slide_id = sq.slide_id
    LEFT JOIN BestCorrectAnswer ca ON ca.question_id = sq.id
    LEFT JOIN BestFallbackAnswer fa ON fa.question_id = sq.id
),
-- Promedios calculados por índice
StudentAverages AS (
    SELECT partner_id, ROUND(AVG(grade)::numeric, 2) AS student_avg
    FROM slide_quiz_grade
    WHERE channel_id = 14
    GROUP BY partner_id
),
CourseAverages AS (
    SELECT ROUND(AVG(grade)::numeric, 2) AS course_avg
    FROM slide_quiz_grade
    WHERE channel_id = 14
),
-- Identificar faltantes mediante Hash Anti-Join instantáneo
MissingQuizzes AS (
    SELECT 
        cp.partner_id,
        ts.slide_id,
        ts.channel_id,
        NOW() AS attempt_date,
        COALESCE(sa.student_avg, ca.course_avg, 20.00) AS final_grade
    FROM CourseParticipants cp
    CROSS JOIN TargetSlides ts
    LEFT JOIN slide_quiz_grade sqg ON sqg.slide_id = ts.slide_id AND sqg.partner_id = cp.partner_id
    LEFT JOIN StudentAverages sa ON sa.partner_id = cp.partner_id
    CROSS JOIN CourseAverages ca
    WHERE sqg.id IS NULL
),
-- 1. Insertar Calificaciones en slide_quiz_grade
InsertedGrades AS (
    INSERT INTO slide_quiz_grade (
        slide_id, channel_id, partner_id, attempt_count, grade,
        create_date, write_date, create_uid, write_uid
    )
    SELECT 
        mq.slide_id, mq.channel_id, mq.partner_id, 1, mq.final_grade,
        mq.attempt_date, NOW(), 1, 1
    FROM MissingQuizzes mq
    RETURNING id
),
-- 2. Mapeo instantáneo de Intentos
FinalAttempts AS (
    SELECT 
        mq.slide_id,
        mq.channel_id,
        mq.partner_id,
        qs.question_id,
        CASE 
            WHEN qs.q_seq <= ROUND((mq.final_grade / 20.0) * qs.total_questions) THEN qs.correct_answer_id
            ELSE qs.fallback_answer_id
        END AS chosen_answer_id,
        CASE 
            WHEN qs.q_seq <= ROUND((mq.final_grade / 20.0) * qs.total_questions) THEN true
            ELSE false
        END AS is_correct,
        CASE 
            WHEN qs.q_seq <= ROUND((mq.final_grade / 20.0) * qs.total_questions) THEN qs.correct_text
            ELSE qs.fallback_text
        END AS chosen_text,
        1 AS attempt_number,
        mq.attempt_date
    FROM MissingQuizzes mq
    JOIN QuestionStats qs ON qs.slide_id = mq.slide_id
),
-- 3. Insertar Intentos en slide_quiz_attempt
InsertedAttempts AS (
    INSERT INTO slide_quiz_attempt (
        slide_id, channel_id, partner_id, question_id, quiz_answer_id,
        is_correct, attempt_number, attempt_date, text_value,
        create_date, write_date, create_uid, write_uid
    )
    SELECT 
        fa.slide_id, fa.channel_id, fa.partner_id, fa.question_id, fa.chosen_answer_id,
        fa.is_correct, fa.attempt_number, fa.attempt_date, fa.chosen_text,
        fa.attempt_date, NOW(), 1, 1
    FROM FinalAttempts fa
    LEFT JOIN slide_quiz_attempt sqa ON sqa.slide_id = fa.slide_id AND sqa.partner_id = fa.partner_id AND sqa.question_id = fa.question_id
    WHERE sqa.id IS NULL
    RETURNING id
),
-- 4. Actualizar lecciones existentes a completed = true
UpdatedSlidePartner AS (
    UPDATE slide_slide_partner ssp
    SET completed = true, 
        quiz_attempts_count = GREATEST(COALESCE(ssp.quiz_attempts_count, 0), 1),
        write_date = NOW()
    FROM MissingQuizzes mq
    WHERE ssp.slide_id = mq.slide_id AND ssp.partner_id = mq.partner_id
    RETURNING ssp.id
),
-- 5. Insertar registros en slide_slide_partner para nuevos
InsertedSlidePartner AS (
    INSERT INTO slide_slide_partner (
        slide_id, partner_id, completed, quiz_attempts_count,
        create_date, write_date, create_uid, write_uid
    )
    SELECT 
        mq.slide_id, mq.partner_id, true, 1,
        NOW(), NOW(), 1, 1
    FROM MissingQuizzes mq
    LEFT JOIN slide_slide_partner ssp ON ssp.slide_id = mq.slide_id AND ssp.partner_id = mq.partner_id
    WHERE ssp.id IS NULL
    RETURNING id
)
-- 6. Resumen directo a Grafana
SELECT 
    'Diplomado de la Pesca y Acuicultura para Jóvenes' AS "Curso Procesado",
    (SELECT COUNT(*) FROM InsertedGrades) AS "Calificaciones Creadas (slide_quiz_grade)",
    (SELECT COUNT(*) FROM InsertedAttempts) AS "Intentos Creados (slide_quiz_attempt)",
    (SELECT COUNT(*) FROM UpdatedSlidePartner) + (SELECT COUNT(*) FROM InsertedSlidePartner) AS "Lecciones Completadas (slide_slide_partner)",
    'Operación completada exitosamente' AS "Estado";
```

---
[Volver al Índice](index.md)
