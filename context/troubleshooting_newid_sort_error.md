---
title: "Diagnóstico y Solución: TypeError NewId en Ordenamiento de Contenidos de Curso"
type: howto
date: 2026-09-07
tags: [elearning, odoo, troubleshooting, newid, slide_slide]
status: active
---

# Diagnóstico y Solución: TypeError NewId al Agregar Contenidos en Cursos de eLearning

## 📌 Contexto de la Incidencia

Al intentar agregar o modificar una lección/contenido (`slide.slide`) dentro de la pestaña **Contenido** del formulario de un curso (`slide.channel`), el cliente web de Odoo lanza un cuadro de diálogo con la siguiente traza de error en el backend:

```text
Traceback (most recent call last):
  File "/usr/lib/python3/dist-packages/odoo/addons/web/controllers/main.py", line 1324, in call_kw
    return self._call_kw(model, method, args, kwargs)
  File "/usr/lib/python3/dist-packages/odoo/models.py", line 6489, in onchange
    record._update_cache(changed_values, validate=False)
  File "/mnt/extra-addons/custom_quiz_elearning/models/slide_slide.py", line 120, in _compute_category_id
    slide_list = sorted(slides, key=lambda s: (s.sequence, s.is_category, s.id))
TypeError: '<' not supported between instances of 'NewId' and 'NewId'
```

---

## 🔍 Análisis de Causa Raíz

### 1. Incompatibilidad de Comparación en `odoo.models.NewId`
Durante la ejecución de eventos interactivos en la interfaz de Odoo (como `onchange`), los registros recién creados no existen aún en la base de datos PostgreSQL. En su lugar, el ORM asigna identificadores virtuales en memoria representados por instancias de `odoo.models.NewId`.

En Python 3, los operadores de ordenación (`<`, `<=`, `>`, `>=`) requieren que los tipos implementen `__lt__`. La clase `NewId`:
1. No implementa `__lt__`.
2. No es comparable con números enteros (`int`) ni con otras instancias de `NewId`.

Cuando dos diapositivas o secciones en memoria comparten el mismo valor de secuencia (`s.sequence`) y estado de categoría (`s.is_category`), la comparación de tuplas de Python recurre al tercer elemento (`s.id`):
```python
(s1.sequence, s1.is_category, s1.id) < (s2.sequence, s2.is_category, s2.id)
```
Al evaluar `NewId_1 < NewId_2` o `int < NewId`, Python aborta con `TypeError`.

### 2. Prioridad Lógica de Encabezados de Sección
En Python, el tipo `bool` evalúa `False < True` (`0 < 1`). Si se utilizaba `s.is_category` directamente en la clave de ordenamiento, los contenidos regulares (`is_category=False`) se ordenaban **antes** que la sección cabecera (`is_category=True`) con igual secuencia, ocasionando que `_compute_category_id` no asociara correctamente el contenido hijo a la sección.

---

## 🛠️ Arquitectura de la Solución Implementada

Se definió una clave de ordenamiento determinista y segura `_slide_sort_key` en [slide_slide.py](file:///home/cfuentesdev/Documentos/cenipa/addons/custom_quiz_elearning/models/slide_slide.py):

```python
def _slide_sort_key(slide):
    """Clave de ordenamiento segura para slide.slide que soporta NewId y números enteros.

    Criterios de orden:
    1. Secuencia (entero, default 0 si es None/False).
    2. Encabezado de sección primero (0 para is_category=True, 1 para contenidos regulares),
       garantizando que la sección preceda a sus lecciones hijas si comparten secuencia.
    3. Identificador de registro:
       - Registros persistidos en BD: (0, slide.id) ordenados numéricamente.
       - Registros en memoria (NewId sin persistir): (1, 0), apoyándose en la estabilidad
         de Timsort para mantener el orden de inserción sin comparar NewId entre sí.
    """
    seq = slide.sequence if slide.sequence is not None else 0
    cat_order = 0 if slide.is_category else 1
    if isinstance(slide.id, int):
        rec_id = (0, slide.id)
    elif getattr(slide, '_origin', None) and isinstance(slide._origin.id, int):
        rec_id = (0, slide._origin.id)
    else:
        rec_id = (1, 0)
    return (seq, cat_order, rec_id)
```

### Propiedades Clave de esta Solución:
1. **Tuplas Uniformes y Comparables:** Todos los elementos comparados (`seq`, `cat_order`, `rec_id[0]`, `rec_id[1]`) son estrictamente números enteros (`int`).
2. **Estabilidad de Timsort:** Si dos nuevos contenidos no persistidos tienen la misma secuencia y categoría, ambos devuelven la clave `(seq, cat_order, (1, 0))`. Como las claves son exactamente idénticas, Python preserva su orden relativo de inserción sin ejecutar ninguna comparación sobre los objetos `NewId`.
3. **Persistidos antes que No Persistidos:** Si un registro en BD (`id=50`) y un registro nuevo (`NewId`) tienen la misma secuencia, `(0, 50) < (1, 0)` ubica al registro de BD primero y al nuevo después.
4. **Protección en Consultas SQL:** En los métodos `_compute_user_attempts_count` y `_compute_user_grade`, se filtraron explícitamente los IDs numéricos (`real_slide_ids = [sid for sid in self.ids if isinstance(sid, int)]`), evitando ejecutar consultas SQL innecesarias o con parámetros virtuales en registros nuevos en memoria.

---

## 🔗 Enlaces Cruzados Relacionados
- [Modelo ORM: Slide](diataxis/models/model_Slide.md)
- [Módulo custom_quiz_elearning](diataxis/modules/module_custom_quiz_elearning.md)
- [Solución a Columna Inexistente tras git pull en Odoo](odoo_module_upgrade_troubleshooting.md)
- [Diagnóstico de Carga: Material de Apoyo 625](troubleshooting_material_apoyo_625.md)
