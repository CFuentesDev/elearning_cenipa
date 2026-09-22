# Guía de Diagnóstico: Error de Columna Inexistente tras git pull en Odoo

## Descripción de la Incidencia

Al realizar un `git pull` en el servidor de Calidad / Producción, la aplicación Odoo genera el siguiente error al renderizar vistas o acceder al canal de E-learning:

```text
psycopg2.errors.UndefinedColumn: column slide_channel.project_template_id does not exist
LINE 1: ...nnel"."restrict_sequence" as "restrict_sequence", "slide_cha...
                                                             ^
psycopg2.errors.InFailedSqlTransaction: current transaction is aborted, commands ignored until end of transaction block
```

## Causa Raíz

En Odoo, el comando `git pull` descarga las modificaciones del código fuente (`.py`, `.xml`, `.js`) al disco duro del servidor, pero **no actualiza automáticamente el esquema de la base de datos PostgreSQL**. 

Al añadirse un nuevo campo Many2one `project_template_id` en el modelo Python `slide.channel` (módulo `custom_quiz_elearning`), el ORM intenta consultar dicho campo en SQL (`SELECT ... slide_channel.project_template_id`). Como el módulo no ha sido actualizado en la base de datos, la columna no existe en PostgreSQL y la transacción es abortada.

---

## Solución Paso a Paso

### Opción 1: Actualización del Módulo desde Terminal / Docker (Recomendado)

Ejecutar el comando de actualización del módulo `custom_quiz_elearning` especificando la base de datos objetivo:

```bash
# Si Odoo se ejecuta dentro de un contenedor Docker (ej. cenipa-web-1):
docker exec -it cenipa-web-1 odoo -c /etc/odoo/odoo.conf -u custom_quiz_elearning -d main --stop-after-init
```

```bash
# Comando con credenciales explícitas de la base de datos (según .env del servidor):
docker exec -it cenipa-web-1 odoo -c /etc/odoo/odoo.conf --db_host db --db_user odooUser --db_password Trustless0-Gradation3-Founder7-Rink2 -u custom_quiz_elearning -d main --stop-after-init
```

Luego, reiniciar el servicio/contenedor de Odoo:

```bash
docker compose restart web  # o systemctl restart odoo
```

### Opción 2: Parche Inmediato mediante SQL (Si el servidor rechaza iniciar Odoo)

Si el servidor de Odoo no inicia o la vista del sitio web se encuentra bloqueada, se puede crear la columna manualmente en PostgreSQL:

```sql
docker exec -it cenipa-db-1 psql -U odoo -d main -c "ALTER TABLE slide_channel ADD COLUMN IF NOT EXISTS project_template_id INTEGER;"
```

Una vez agregada la columna en la base de datos, proceder a actualizar el módulo desde la terminal o desde la interfaz web (**Aplicaciones** -> **custom_quiz_elearning** -> **Actualizar**).

---

## Carga de la Plantilla de Proyecto en Servidores Remotos

Una vez actualizado el módulo, se puede ejecutar el script XML-RPC [load_template_xmlrpc.py](file:///home/cfuentesdev/Documents/cenipa/addons/load_template_xmlrpc.py) apuntando a la URL y credenciales del servidor de calidad para autogenerar la estructura de la plantilla de proyecto.

### Opción 3: Limpieza de Vistas Obsoletas en PostgreSQL (`ParseError: El campo X no existe`)

Si al actualizar el módulo aparece un error de validación de vista similar a:
```text
odoo.tools.convert.ParseError: while parsing /mnt/extra-addons/custom_quiz_elearning/views/slide_slide_views.xml
El campo "project_phase_ids" no existe en el modelo "slide.channel"
View error context: {'view': ir.ui.view(2061,)}
```

Esto sucede porque la base de datos conserva la arquitectura XML antigua de la vista (registrada previamente en la tabla `ir_ui_view`).

**Solución mediante SQL:**

Ejecutar la eliminación de las vistas desactualizadas directamente en la base de datos para que Odoo las vuelva a generar desde los archivos XML del disco:

```bash
# 1. Eliminar registros de vistas heredadas obsoletas de la base de datos
docker exec -it cenipa-db-1 psql -U odooUser -d main -c "DELETE FROM ir_ui_view WHERE name LIKE '%slide.channel.form.inherit%';"
docker exec -it cenipa-db-1 psql -U odooUser -d main -c "DELETE FROM ir_model_data WHERE module = 'custom_quiz_elearning' AND name LIKE 'view_slide_channel_form_inherit%';"

# 2. Ejecutar la actualización del módulo
docker exec -it cenipa-web-1 odoo -c /etc/odoo/odoo.conf --db_host db --db_user odooUser --db_password Trustless0-Gradation3-Founder7-Rink2 -u custom_quiz_elearning -d main --stop-after-init

# 3. Reiniciar el contenedor
docker compose restart web
```

---

## Caso Específico: `slide_project_deliverable.project_template_id`

### Error
```text
psycopg2.errors.UndefinedColumn: column "project_template_id" of relation "slide_project_deliverable" does not exist
LINE 1: UPDATE "slide_project_deliverable" SET "project_template_id"...
```

### Causa Raíz
En el modelo `slide.project.deliverable` (`addons/custom_quiz_elearning/models/slide_project.py`), el campo relacional hacia la plantilla:
```python
project_template_id = fields.Many2one(related='project_id.form_template_id', store=True, readonly=True)
```
tenía configurado `store=True`. Al dispararse una sincronización o `flush()` del ORM, Odoo intentó ejecutar un `UPDATE` en la tabla física de entregables. Al no haberse actualizado el módulo tras añadir este atributo, la columna física no existía en PostgreSQL.

### Solución Definitiva en Código
Dado que `project_template_id` solo se utiliza en memoria para limitar el dominio de selección de fases (`domain="[('template_id', '=', project_template_id)]"`), no requiere persistirse físicamente en la base de datos (al igual que `project_channel_id`).

Se retira `store=True`:
```python
project_template_id = fields.Many2one(related='project_id.form_template_id', readonly=True)
```
Esto elimina inmediatamente las sentencias `UPDATE` en SQL hacia `slide_project_deliverable` y resuelve el error sin necesidad de alterar el esquema de PostgreSQL.

### Solución Alternativa en PostgreSQL (Si se mantiene `store=True`)
En caso de requerir la columna física en el esquema de base de datos:
```sql
docker exec -it cenipa-db-1 psql -U odooUser -d main -c "ALTER TABLE slide_project_deliverable ADD COLUMN IF NOT EXISTS project_template_id INTEGER;"
```

---
- [Volver al Índice General de Documentación](index.md)

