#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script de Carga de Plantilla de Proyecto mediante Odoo XML-RPC API.
Carga la 'Plantilla Oficial: Proyecto de Diplomado' con sus 5 Fases y todos sus campos dinámicos y sumatorias.
"""

import sys
import os
import argparse
import xmlrpc.client
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')
logger = logging.getLogger(__name__)

def parse_args():
    parser = argparse.ArgumentParser(description='Carga la plantilla de proyecto en Odoo vía XML-RPC.')
    parser.add_argument('--url', default=os.getenv('ODOO_URL', 'http://localhost:9069'), help='URL del servidor Odoo (default: http://localhost:9069)')
    parser.add_argument('--db', default=os.getenv('ODOO_DB', 'main'), help='Nombre de la base de datos (default: main)')
    parser.add_argument('--user', default=os.getenv('ODOO_USER', 'main'), help='Usuario de Odoo (default: main)')
    parser.add_argument('--password', default=os.getenv('ODOO_PASSWORD', 'admin_password_123'), help='Contraseña de usuario de Odoo')
    return parser.parse_args()

def connect(url, db, user, password):
    logger.info(f"Conectando a {url} (DB: {db}, User: {user})...")
    common = xmlrpc.client.ServerProxy(f'{url}/xmlrpc/2/common')
    uid = common.authenticate(db, user, password, {})
    if not uid:
        logger.error("Error de autenticación en Odoo XML-RPC. Verifique credenciales.")
        sys.exit(1)
    logger.info(f"Autenticado exitosamente en Odoo via XML-RPC. UID: {uid}")
    models = xmlrpc.client.ServerProxy(f'{url}/xmlrpc/2/object')
    return uid, models

def run_xmlrpc_load(url='http://localhost:9069', db='main', user='main', password='admin_password_123'):
    uid, models = connect(url, db, user, password)

    def execute(model, method, args=None, kwargs=None):
        if args is None:
            args = []
        if kwargs is None:
            kwargs = {}
        return models.execute_kw(db, uid, password, model, method, args, kwargs)

    # 1. Obtener Canal (Curso)
    channels = execute('slide.channel', 'search_read', [[('name', 'ilike', 'prueba')]], {'fields': ['id', 'name'], 'limit': 1})
    if not channels:
        channels = execute('slide.channel', 'search_read', [[]], {'fields': ['id', 'name'], 'limit': 1})
    
    if not channels:
        logger.error("No se encontró ningún curso (slide.channel).")
        sys.exit(1)

    channel_id = channels[0]['id']
    logger.info(f"Curso asociado: '{channels[0]['name']}' (ID: {channel_id})")

    # 2. Limpiar Proyectos y Plantillas Anteriores
    template_name = 'Plantilla Oficial: Proyecto de Diplomado'
    old_templates = execute('slide.project.form.template', 'search', [[('name', '=', template_name)]])
    
    if old_templates:
        # Eliminar entregables
        old_deliverables = execute('slide.project.deliverable', 'search', [[]])
        if old_deliverables:
            logger.info(f"Eliminando entregables anteriores (IDs: {old_deliverables})...")
            execute('slide.project.deliverable', 'unlink', [old_deliverables])

        # Eliminar proyectos anteriores
        old_projects = execute('slide.project', 'search', [[('channel_id', '=', channel_id)]])
        if old_projects:
            logger.info(f"Eliminando proyectos anteriores (IDs: {old_projects})...")
            execute('slide.project', 'unlink', [old_projects])

        # Eliminar plantillas anteriores (con cascada a sus fases y campos)
        logger.info(f"Eliminando plantillas anteriores (IDs: {old_templates})...")
        execute('slide.project.form.template', 'unlink', [old_templates])
        logger.info("Limpieza de datos anteriores completada.")

    # 3. Crear Nueva Plantilla
    template_id = execute('slide.project.form.template', 'create', [{'name': template_name}])
    logger.info(f"Plantilla creada: '{template_name}' (ID: {template_id})")

    execute('slide.channel', 'write', [[channel_id], {'project_template_id': template_id}])
    logger.info("Plantilla asignada como predeterminada del curso.")

    # Helper para Fases
    def create_phase(name, seq):
        phase_id = execute('slide.project.phase', 'create', [{
            'name': name,
            'sequence': seq,
            'template_id': template_id
        }])
        logger.info(f"  [Fase] Creada: {name} (ID: {phase_id})")
        return phase_id

    # Helper para Campos
    def create_field(phase_id, name, field_type='char', seq=10, required=False, target_model_id=None, single_row=False, target_column_id=None, is_computed=False, compute_logic=False):
        data = {
            'template_id': template_id,
            'phase_id': phase_id,
            'name': name,
            'field_type': field_type,
            'sequence': seq,
            'required': required,
            'single_row': single_row,
            'is_computed': is_computed
        }
        if compute_logic:
            data['compute_logic'] = compute_logic
        if target_model_id:
            data['target_model_id'] = target_model_id
        if target_column_id:
            data['target_column_id'] = target_column_id
        field_id = execute('slide.project.form.field', 'create', [data])
        return field_id

    def add_options(field_id, options):
        for idx, opt in enumerate(options):
            execute('slide.project.form.field.option', 'create', [{
                'field_id': field_id,
                'name': opt,
                'sequence': idx * 10
            }])

    def add_column_options(column_id, options):
        for idx, opt in enumerate(options):
            execute('slide.project.form.field.option', 'create', [{
                'column_id': column_id,
                'name': opt,
                'sequence': idx * 10
            }])

    def create_column(field_id, name, col_type='char', seq=10, sequence_format=None, correlative_field_id=None, correlative_column_id=None):
        data = {
            'field_id': field_id,
            'name': name,
            'column_type': col_type,
            'sequence': seq
        }
        if sequence_format:
            data['sequence_format'] = sequence_format
        if correlative_field_id:
            data['correlative_field_id'] = correlative_field_id
        if correlative_column_id:
            data['correlative_column_id'] = correlative_column_id
        return execute('slide.project.form.composite.column', 'create', [data])

    # ==========================================
    # FASE I: Datos Generales
    # ==========================================
    logger.info("Creando Fase I: Datos Generales...")
    phase1_id = create_phase('Fase I: Datos Generales', 10)

    f_sector = create_field(phase1_id, 'Sector', 'selection', 10)
    add_options(f_sector, ['Pesca y Acuicultura'])

    f_subsector = create_field(phase1_id, 'Sub-sector', 'selection', 20)
    add_options(f_subsector, ['Pesca Sostenible', 'Acuicultura Marina', 'Piscicultura Continental', 'Cadena de Valor'])

    # Aliados
    f_aliados = create_field(phase1_id, 'Relación con posibles aliados', 'composite', 30)
    create_column(f_aliados, 'Nombre', 'char', 10)
    create_column(f_aliados, 'Rif / Cédula', 'char', 20)
    create_column(f_aliados, 'Dirección', 'char', 30)
    col_cadena = create_column(f_aliados, 'Cadena de Valor', 'selection', 40)
    add_column_options(col_cadena, ['Piscícultura Continental', 'Acuícultura Marina', 'Pesca Sostenible', 'Otro'])

    col_alianza = create_column(f_aliados, 'Tipo de Alianza', 'selection', 50)
    add_column_options(col_alianza, ['Financiera', 'Estratégica', 'Institucional', 'Tecnológica', 'Comercial'])

    # Empleos y Beneficiarios
    create_field(phase1_id, 'Empleos Masculinos Generados', 'integer', 40)
    create_field(phase1_id, 'Empleos Femeninos Generados', 'integer', 50)

    create_field(phase1_id, 'Beneficiarios Directos Masculinos', 'integer', 60)
    create_field(phase1_id, 'Beneficiarios Directos Femeninos', 'integer', 70)
    create_field(phase1_id, 'Beneficiarios Indirectos Masculinos', 'integer', 80)
    create_field(phase1_id, 'Beneficiarios Indirectos Femeninos', 'integer', 90)

    create_field(phase1_id, 'Objetivo General del Proyecto', 'text', 100)

    # Objetivos Específicos como Tabla Compuesta con Identificador
    f_oe = create_field(phase1_id, 'Objetivos Específicos del Proyecto', 'composite', 110)
    col_oe_ident = create_column(f_oe, 'Identificador', 'auto_sequence', 10, sequence_format='OE-{0}')
    create_column(f_oe, 'Descripción del Objetivo Específico', 'char', 20)

    # ==========================================
    # FASE II: Indicadores del Proyecto
    # ==========================================
    logger.info("Creando Fase II: Indicadores del Proyecto...")
    phase2_id = create_phase('Fase II: Indicadores del Proyecto', 20)

    create_field(phase2_id, 'Planteamiento del problema', 'text', 10)
    create_field(phase2_id, 'Causas complementarias', 'text', 20)
    create_field(phase2_id, 'Justificación del proyecto', 'text', 30)

    # Indicadores Table
    f_indicadores = create_field(phase2_id, 'Indicadores', 'composite', 40)
    create_column(f_indicadores, 'Descripción del Indicador', 'char', 10)

    create_field(phase2_id, 'Fecha de la Última Data', 'date', 50, is_computed=True, compute_logic='last_biometric_sample')
    f_tiempo = create_field(phase2_id, 'Tiempo de Impacto', 'selection', 60)
    add_options(f_tiempo, ['Corto Plazo', 'Mediano Plazo', 'Largo Plazo'])

    create_field(phase2_id, 'Descripción del Bien o Servicio (resultados)', 'text', 70)
    create_field(phase2_id, 'Meta del Proyecto', 'char', 80)
    create_field(phase2_id, 'Unidad de Medida', 'char', 90)

    # Distribución Mensual
    f_dist = create_field(phase2_id, 'Distribución de la Meta Física del Proyecto', 'composite', 100, single_row=True)
    meses = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre']
    for i, mes in enumerate(meses):
        create_column(f_dist, mes, 'float', 20 + (i*10))
    create_column(f_dist, 'Total', 'computed_sum_horizontal', 200)

    # ==========================================
    # FASE III: Análisis Ambiental y Estratégico
    # ==========================================
    logger.info("Creando Fase III: FODA e Impacto Ambiental...")
    phase3_id = create_phase('Fase III: FODA e Impacto Ambiental', 30)

    f_foda = create_field(phase3_id, 'Matriz FODA', 'composite', 10)
    col_tipo = create_column(f_foda, 'Tipo', 'selection', 10)
    add_column_options(col_tipo, ['Fortaleza', 'Oportunidad', 'Debilidad', 'Amenaza'])
    create_column(f_foda, 'Descripción', 'char', 20)

    f_ambiental = create_field(phase3_id, 'Matriz de Impacto Ambiental', 'composite', 20)
    create_column(f_ambiental, 'Descripción del Impacto', 'char', 10)

    c_nat = create_column(f_ambiental, 'Naturaleza', 'selection', 20)
    add_column_options(c_nat, ['Beneficioso', 'Perjudicial', 'No aplica'])

    c_int = create_column(f_ambiental, 'Intensidad', 'selection', 30)
    add_column_options(c_int, ['Baja', 'Media', 'Alta', 'Muy alta', 'No aplica'])

    c_mom = create_column(f_ambiental, 'Momento', 'selection', 40)
    add_column_options(c_mom, ['Largo plazo', 'Mediano plazo', 'Inmediato', 'Crítico', 'No aplica'])

    c_per = create_column(f_ambiental, 'Persistencia', 'selection', 50)
    add_column_options(c_per, ['Fugaz', 'Temporal', 'Permanente', 'No aplica'])

    # ==========================================
    # FASE IV: Acciones Específicas
    # ==========================================
    logger.info("Creando Fase IV: Acciones Específicas y Financiamiento...")
    phase4_id = create_phase('Fase IV: Acciones Específicas y Financiamiento', 40)

    f_acciones = create_field(phase4_id, 'Acciones Específicas', 'composite', 10)
    col_acc_nombre = create_column(f_acciones, 'Acción Específica', 'char', 10)
    create_column(f_acciones, 'Meta', 'float', 20)
    create_column(f_acciones, 'Unidad de Medida', 'char', 30)
    create_column(f_acciones, 'Ponderación (%)', 'float', 40)
    create_column(f_acciones, 'Total ($)', 'float', 50)

    # Distribución Financiera vinculada con Sumatoria Horizontal
    f_finanzas = create_field(phase4_id, 'Distribución Financiera por Mes ($)', 'composite', 20)
    create_column(f_finanzas, 'Acción Específica', 'correlative_selection', 10, correlative_field_id=f_acciones, correlative_column_id=col_acc_nombre)
    for i, mes in enumerate(meses):
        create_column(f_finanzas, mes, 'float', 20 + (i*10))
    create_column(f_finanzas, 'Total ($)', 'computed_sum_horizontal', 200)

    # ==========================================
    # FASE V: Presupuesto Detallado
    # ==========================================
    logger.info("Creando Fase V: Presupuesto Detallado...")
    phase5_id = create_phase('Fase V: Presupuesto Detallado', 50)

    # Actividades de Anteproyecto con auto-secuencia
    f_act = create_field(phase5_id, 'Actividades (Formato Anteproyecto)', 'composite', 10)
    col_act_ident = create_column(f_act, 'Identificador', 'auto_sequence', 10, sequence_format='ACT{0:02d}')
    create_column(f_act, 'Actividad', 'char', 20)
    create_column(f_act, 'Unidad de Medida', 'char', 30)
    create_column(f_act, 'Meta Física', 'float', 40)
    create_column(f_act, 'Empleos Directos', 'integer', 50)
    col_monto = create_column(f_act, 'Monto', 'float', 60)

    # Sumatoria vertical del monto de actividades
    create_field(phase5_id, 'Cantidad total del Proyecto (Monto)', 'computed_sum_table', 15, target_column_id=col_monto)

    # Desglose de Gastos vinculado a las Actividades con Multiplicación Automática
    f_gastos = create_field(phase5_id, 'Desglose de Gastos por Actividad', 'composite', 20)
    create_column(f_gastos, 'Identificador Actividad', 'correlative_selection', 10, correlative_field_id=f_act, correlative_column_id=col_act_ident)
    create_column(f_gastos, 'Material o Servicio', 'char', 20)
    create_column(f_gastos, 'Unidad de Medida', 'char', 30)
    create_column(f_gastos, 'Cantidad', 'float', 40)
    create_column(f_gastos, 'Costo Unitario', 'float', 50)
    create_column(f_gastos, 'Total', 'computed_multiply', 60)

    # ==========================================
    # PROYECTO DE PRUEBA
    # ==========================================
    logger.info("Creando Proyecto Piloto de Prueba...")
    project_id = execute('slide.project', 'create', [{
        'name': 'Proyecto Piloto: Diplomado 2026',
        'description': 'Proyecto autogenerado vía XML-RPC',
        'channel_id': channel_id,
        'form_template_id': template_id,
        'phase_id': phase1_id
    }])

    logger.info("==========================================")
    logger.info("¡PLANTILLA CARGADA EXITOSAMENTE VÍA XML-RPC!")
    logger.info(f"Template ID: {template_id}")
    logger.info(f"Proyecto Piloto ID: {project_id}")
    logger.info("==========================================")

if __name__ == '__main__':
    args = parse_args()
    run_xmlrpc_load(url=args.url, db=args.db, user=args.user, password=args.password)
