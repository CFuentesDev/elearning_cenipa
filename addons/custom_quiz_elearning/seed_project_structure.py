# -*- coding: utf-8 -*-
from odoo import api, SUPERUSER_ID
import logging

_logger = logging.getLogger(__name__)

def run(env):
    _logger.info("Iniciando semilla de Estructura de Proyecto Dinámico...")

    # 1. Obtener Canal (Curso)
    channel = env['slide.channel'].search([('name', 'ilike', 'prueba')], limit=1)
    if not channel:
        channel = env['slide.channel'].search([], limit=1)
    
    if not channel:
        _logger.error("No se encontró ningún curso (slide.channel).")
        return

    # 2. Limpiar Plantillas Anteriores
    template_name = 'Plantilla Oficial: Proyecto de Diplomado'
    old_templates = env['slide.project.form.template'].search([('name', '=', template_name)])
    if old_templates:
        old_templates.unlink()
        _logger.info("Plantillas anteriores eliminadas.")

    # 3. Crear Nueva Plantilla
    template = env['slide.project.form.template'].create({
        'name': template_name
    })
    
    channel.project_template_id = template.id

    # Helper para Fases
    def create_phase(name, seq):
        return env['slide.project.phase'].create({
            'name': name,
            'sequence': seq,
            'template_id': template.id
        })

    # Helper para Campos
    def create_field(phase, name, type='char', seq=10, required=False, target_model=None, single_row=False, target_column=None, is_computed=False, compute_logic=False):
        data = {
            'template_id': template.id,
            'phase_id': phase.id,
            'name': name,
            'field_type': type,
            'sequence': seq,
            'required': required,
            'target_model_id': target_model.id if target_model else False,
            'single_row': single_row,
            'target_column_id': target_column.id if target_column else False,
            'is_computed': is_computed
        }
        if compute_logic:
            data['compute_logic'] = compute_logic
        return env['slide.project.form.field'].create(data)
        
    def add_options(field, options):
        for idx, opt in enumerate(options):
            env['slide.project.form.field.option'].create({
                'field_id': field.id,
                'name': opt,
                'sequence': idx * 10
            })
            
    def add_column_options(column, options):
        for idx, opt in enumerate(options):
            env['slide.project.form.field.option'].create({
                'column_id': column.id,
                'name': opt,
                'sequence': idx * 10
            })

    def create_column(field, name, type='char', seq=10, sequence_format=False, correlative_field=None, correlative_column=None):
        data = {
            'field_id': field.id,
            'name': name,
            'column_type': type,
            'sequence': seq
        }
        if sequence_format:
            data['sequence_format'] = sequence_format
        if correlative_field:
            data['correlative_field_id'] = correlative_field.id
        if correlative_column:
            data['correlative_column_id'] = correlative_column.id
        return env['slide.project.form.composite.column'].create(data)

    # ==========================================
    # FASE I: Datos Generales
    # ==========================================
    phase1 = create_phase('Fase I: Datos Generales', 10)
    
    f_sector = create_field(phase1, 'Sector', 'selection', 10)
    add_options(f_sector, ['Pesca y Acuicultura'])
    
    f_subsector = create_field(phase1, 'Sub-sector', 'selection', 20)
    add_options(f_subsector, ['Pesca Sostenible', 'Acuicultura Marina', 'Piscicultura Continental', 'Cadena de Valor'])
    
    # Aliados
    f_aliados = create_field(phase1, 'Relación con posibles aliados', 'composite', 30)
    create_column(f_aliados, 'Nombre', 'char', 10)
    create_column(f_aliados, 'Rif / Cédula', 'char', 20)
    create_column(f_aliados, 'Dirección', 'char', 30)
    col_cadena = create_column(f_aliados, 'Cadena de Valor', 'selection', 40)
    add_column_options(col_cadena, ['Piscícultura Continental', 'Acuícultura Marina', 'Pesca Sostenible', 'Otro'])
    
    col_alianza = create_column(f_aliados, 'Tipo de Alianza', 'selection', 50)
    add_column_options(col_alianza, ['Financiera', 'Estratégica', 'Institucional', 'Tecnológica', 'Comercial'])
    
    # Empleos y Beneficiarios
    create_field(phase1, 'Empleos Masculinos Generados', 'integer', 40)
    create_field(phase1, 'Empleos Femeninos Generados', 'integer', 50)
    
    create_field(phase1, 'Beneficiarios Directos Masculinos', 'integer', 60)
    create_field(phase1, 'Beneficiarios Directos Femeninos', 'integer', 70)
    create_field(phase1, 'Beneficiarios Indirectos Masculinos', 'integer', 80)
    create_field(phase1, 'Beneficiarios Indirectos Femeninos', 'integer', 90)
    
    create_field(phase1, 'Objetivo General del Proyecto', 'text', 100)

    # Objetivos Específicos como Tabla Compuesta con Identificador
    f_oe = create_field(phase1, 'Objetivos Específicos del Proyecto', 'composite', 110)
    col_oe_ident = create_column(f_oe, 'Identificador', 'auto_sequence', 10, sequence_format='OE-{0}')
    create_column(f_oe, 'Descripción del Objetivo Específico', 'char', 20)


    # ==========================================
    # FASE II: Indicadores del Proyecto
    # ==========================================
    phase2 = create_phase('Fase II: Indicadores del Proyecto', 20)
    
    create_field(phase2, 'Planteamiento del problema', 'text', 10)
    create_field(phase2, 'Causas complementarias', 'text', 20)
    create_field(phase2, 'Justificación del proyecto', 'text', 30)
    
    # Indicadores Table
    f_indicadores = create_field(phase2, 'Indicadores', 'composite', 40)
    create_column(f_indicadores, 'Descripción del Indicador', 'char', 10)
    
    create_field(phase2, 'Fecha de la Última Data', 'date', 50, is_computed=True, compute_logic='last_biometric_sample')
    f_tiempo = create_field(phase2, 'Tiempo de Impacto', 'selection', 60)
    add_options(f_tiempo, ['Corto Plazo', 'Mediano Plazo', 'Largo Plazo'])
    
    create_field(phase2, 'Descripción del Bien o Servicio (resultados)', 'text', 70)
    create_field(phase2, 'Meta del Proyecto', 'char', 80)
    create_field(phase2, 'Unidad de Medida', 'char', 90)
    
    # Distribucion Mensual
    f_dist = create_field(phase2, 'Distribución de la Meta Física del Proyecto', 'composite', 100, single_row=True)
    meses = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre']
    for i, mes in enumerate(meses):
        create_column(f_dist, mes, 'float', 20 + (i*10))
    create_column(f_dist, 'Total', 'computed_sum_horizontal', 200)


    # ==========================================
    # FASE III: Análisis Ambiental y Estratégico
    # ==========================================
    phase3 = create_phase('Fase III: FODA e Impacto Ambiental', 30)
    
    f_foda = create_field(phase3, 'Matriz FODA', 'composite', 10)
    col_tipo = create_column(f_foda, 'Tipo', 'selection', 10)
    add_column_options(col_tipo, ['Fortaleza', 'Oportunidad', 'Debilidad', 'Amenaza'])
    create_column(f_foda, 'Descripción', 'char', 20)
    
    f_ambiental = create_field(phase3, 'Matriz de Impacto Ambiental', 'composite', 20)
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
    phase4 = create_phase('Fase IV: Acciones Específicas y Financiamiento', 40)
    
    f_acciones = create_field(phase4, 'Acciones Específicas', 'composite', 10)
    col_acc_nombre = create_column(f_acciones, 'Acción Específica', 'char', 10)
    create_column(f_acciones, 'Meta', 'float', 20)
    create_column(f_acciones, 'Unidad de Medida', 'char', 30)
    create_column(f_acciones, 'Ponderación (%)', 'float', 40)
    create_column(f_acciones, 'Total ($)', 'float', 50)
    
    # Distribución Financiera vinculada con Sumatoria Horizontal
    f_finanzas = create_field(phase4, 'Distribución Financiera por Mes ($)', 'composite', 20)
    create_column(f_finanzas, 'Acción Específica', 'correlative_selection', 10, correlative_field=f_acciones, correlative_column=col_acc_nombre)
    for i, mes in enumerate(meses):
        create_column(f_finanzas, mes, 'float', 20 + (i*10))
    create_column(f_finanzas, 'Total ($)', 'computed_sum_horizontal', 200)


    # ==========================================
    # FASE V: Presupuesto Detallado
    # ==========================================
    phase5 = create_phase('Fase V: Presupuesto Detallado', 50)
    
    # Actividades con auto-secuencia
    f_act = create_field(phase5, 'Actividades (Formato Anteproyecto)', 'composite', 10)
    col_act_ident = create_column(f_act, 'Identificador', 'auto_sequence', 10, sequence_format='ACT{0:02d}')
    create_column(f_act, 'Actividad', 'char', 20)
    create_column(f_act, 'Unidad de Medida', 'char', 30)
    create_column(f_act, 'Meta Física', 'float', 40)
    create_column(f_act, 'Empleos Directos', 'integer', 50)
    col_monto = create_column(f_act, 'Monto', 'float', 60)
    
    create_field(phase5, 'Cantidad total del Proyecto (Monto)', 'computed_sum_table', 15, target_column=col_monto)
    
    # Desglose de Gastos vinculado a las Actividades con Multiplicación Automática
    f_gastos = create_field(phase5, 'Desglose de Gastos por Actividad', 'composite', 20)
    create_column(f_gastos, 'Identificador Actividad', 'correlative_selection', 10, correlative_field=f_act, correlative_column=col_act_ident)
    create_column(f_gastos, 'Material o Servicio', 'char', 20)
    create_column(f_gastos, 'Unidad de Medida', 'char', 30)
    create_column(f_gastos, 'Cantidad', 'float', 40)
    create_column(f_gastos, 'Costo Unitario', 'float', 50)
    create_column(f_gastos, 'Total', 'computed_multiply', 60)


    # ==========================================
    # PROYECTO DE PRUEBA
    # ==========================================
    _logger.info("Creando Proyecto de Prueba...")
    project = env['slide.project'].create({
        'name': 'Proyecto Piloto: Diplomado 2026',
        'description': 'Proyecto autogenerado desde el script semilla',
        'channel_id': channel.id,
        'form_template_id': template.id,
        'phase_id': phase1.id
    })
    
    env.cr.commit()
    _logger.info("¡Semilla ejecutada con éxito!")
    print("SUCCESS_SEED")

if __name__ == '__main__':
    # Odoo shell execution context provides `env`
    run(env)
