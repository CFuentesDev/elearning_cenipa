# Diagnóstico y Corrección: Material de Apoyo no Carga (Slide ID: 625)

**URL Afectada:** `https://plataformaeducativa.cenipa.gob.ve/slides/slide/material-de-apoyo-625?fullscreen=1`  
**Fecha:** 2026-08-28  
**Componentes Relacionados:** `addons/custom_quiz_elearning/models/slide_slide.py`, `addons/custom_quiz_elearning/controllers/main.py`, `website_slides`

---

## 1. Posibles Causas Técnicas

### Causa A: Bloqueo por Prelación Secuencial (`is_locked_by_sequence`)
En `custom_quiz_elearning/models/slide_slide.py`, si el curso tiene activo `channel_id.restrict_sequence = True` (Forzar Prelación):
- El método `_compute_is_locked_by_sequence` bloquea la lección 625 si el estudiante no tiene completada la lección anterior en la secuencia (`slide.slide.partner.completed = True`).
- En el controlador `slide_view` ([main.py](file:///home/cfuentesdev/Documentos/cenipa/addons/custom_quiz_elearning/controllers/main.py#L108-L109)):
  ```python
  if slide.is_locked_by_sequence:
      return request.redirect('/slides/%s' % (slide.channel_id.id))
  ```
  Esto provoca que los participantes que entran al enlace sean rebotados automáticamente a la página principal del curso, manifestando que "no les carga el material".

### Causa B: Adjunto / Archivo Binario Inaccesible (`ir.attachment`)
- Si el material de apoyo es un PDF o documento y su registro en `ir.attachment` tiene `public = False` o el binario no está disponible en el `filestore` del servidor.

### Causa C: Visibilidad / Publicación
- Si `slide_slide.is_published = False` o la categoría que lo contiene está despublicada para los estudiantes del portal.

---

## 2. Consultas SQL de Diagnóstico Rápido

### Consulta 1: Estado General de la Lección y su Curso
```sql
SELECT 
    ss.id AS slide_id,
    ss.name AS slide_name,
    ss.slide_type,
    ss.sequence,
    ss.is_published,
    ss.active,
    sc.id AS channel_id,
    sc.name AS channel_name,
    sc.restrict_sequence AS prelacion_activa,
    sc.is_published AS channel_published
FROM slide_slide ss
JOIN slide_channel sc ON ss.channel_id = sc.id
WHERE ss.id = 625;
```

### Consulta 2: Diagnóstico de Bloqueo por Lección Previa
```sql
WITH slides_ordenadas AS (
    SELECT 
        ss.id,
        ss.name,
        ss.sequence,
        ss.channel_id,
        LAG(ss.id) OVER (PARTITION BY ss.channel_id ORDER BY ss.sequence, ss.id) AS previous_slide_id
    FROM slide_slide ss
    JOIN slide_channel sc ON ss.channel_id = sc.id
    WHERE ss.is_published = true AND ss.is_category = false
)
SELECT 
    so.id AS slide_actual_id,
    so.name AS slide_actual_nombre,
    so.previous_slide_id,
    prev.name AS slide_previa_nombre,
    COUNT(scp.partner_id) AS total_estudiantes_curso,
    COUNT(CASE WHEN ssp_prev.completed = true THEN 1 END) AS completaron_previa,
    COUNT(CASE WHEN ssp_prev.completed IS NULL OR ssp_prev.completed = false THEN 1 END) AS bloqueados_sin_previa
FROM slides_ordenadas so
JOIN slide_channel_partner scp ON scp.channel_id = so.channel_id
LEFT JOIN slide_slide prev ON prev.id = so.previous_slide_id
LEFT JOIN slide_slide_partner ssp_prev ON ssp_prev.slide_id = so.previous_slide_id AND ssp_prev.partner_id = scp.partner_id
WHERE so.id = 625
GROUP BY so.id, so.name, so.previous_slide_id, prev.name;
```

### Consulta 3: Verificar Archivos Adjuntos
```sql
SELECT 
    id, 
    name, 
    mimetype, 
    file_size, 
    public, 
    res_model, 
    res_id
FROM ir_attachment 
WHERE res_model = 'slide.slide' AND res_id = 625;
```

---

## 3. Acciones de Corrección en Odoo Shell

```bash
docker compose -f docker-compose.odoo.yaml exec web odoo shell -c /etc/odoo/odoo.conf -d main
```

```python
slide = env['slide.slide'].browse(625)
print(f"Slide: {slide.name} | Tipo: {slide.slide_type} | Canal: {slide.channel_id.name}")

# 1. Asegurar que los adjuntos sean públicos
attachments = env['ir.attachment'].search([('res_model', '=', 'slide.slide'), ('res_id', '=', 625)])
for att in attachments:
    if not att.public:
        att.sudo().write({'public': True})

# 2. Si el material debe ser de libre acceso sin prelación:
# Opción: Si la lección anterior tenía quiz pendiente, evaluar reset o marcar completed
env.cr.commit()
```

---
[Volver al Índice Principal](index.md)

