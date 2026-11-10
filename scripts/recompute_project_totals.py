# -*- coding: utf-8 -*-
"""
Script para recomputar masivamente todos los campos y totales de proyectos en Odoo CENIPA.
Uso en el servidor:
  docker exec -i cenipa-web-1 odoo shell -c /etc/odoo/odoo.conf -d main < scripts/recompute_project_totals.py
"""
import logging

_logger = logging.getLogger('cenipa.recompute')
print(">>> Iniciando recomputo masivo de totales y campos calculados...")

try:
    env['slide.project'].action_recompute_all_totals()
    env.cr.commit()
    print(">>> ¡RECOMPUTO COMPLETADO EXITOSAMENTE Y PERSISTIDO EN BASE DE DATOS!")
except Exception as e:
    env.cr.rollback()
    print(f">>> ERROR al recomputar: {e}")
