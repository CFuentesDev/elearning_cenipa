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

---
- [Volver al Índice General de Documentación](index.md)

