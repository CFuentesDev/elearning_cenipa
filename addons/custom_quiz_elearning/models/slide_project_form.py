# -*- coding: utf-8 -*-
import logging
from odoo import models, fields, api

_logger = logging.getLogger(__name__)

class SlideProjectPhase(models.Model):
    _inherit = 'slide.project.phase'

    predecessor_phase_id = fields.Many2one('slide.project.phase', string='Fase Predecesora')

class SlideProjectFormTemplate(models.Model):
    _name = 'slide.project.form.template'
    _description = 'Plantilla de Formulario Dinámico'

    name = fields.Char(string='Nombre de la Plantilla', required=True)
    phase_ids = fields.One2many('slide.project.phase', 'template_id', string='Fases')
    field_ids = fields.One2many('slide.project.form.field', 'template_id', string='Campos')

class SlideProjectFormField(models.Model):
    _name = 'slide.project.form.field'
    _description = 'Campo de Formulario Dinámico'
    _order = 'sequence, id'

    template_id = fields.Many2one('slide.project.form.template', string='Plantilla', required=True, ondelete='cascade')
    phase_id = fields.Many2one('slide.project.phase', string='Fase Asignada')
    name = fields.Char(string='Etiqueta (Label)', required=True)
    tab_name = fields.Char(string='Pestaña', default='General', help='Nombre de la pestaña bajo la cual se mostrará este campo.')
    sequence = fields.Integer(string='Secuencia', default=10)
    field_type = fields.Selection([
        ('char', 'Texto Corto'),
        ('text', 'Texto Multilínea'),
        ('integer', 'Número Entero'),
        ('float', 'Número Decimal'),
        ('date', 'Fecha'),
        ('email', 'Correo Electrónico'),
        ('boolean', 'Casilla de Verificación'),
        ('selection', 'Lista Desplegable'),
        ('many2one', 'Relación (Odoo)'),
        ('composite', 'Tabla Compuesta'),
        ('computed_sum_table', 'Sumatoria Vertical de Tabla')
    ], string='Tipo de Campo', required=True)
    
    required = fields.Boolean(string='Obligatorio', default=False)
    single_row = fields.Boolean(string='Fila Única (Tablas)', help='Solo permite una fila en la tabla.', default=False)
    is_computed = fields.Boolean(string='Calculado Automáticamente', default=False)
    compute_logic = fields.Selection([
        ('last_project_update', 'Última Carga/Actualización de Datos del Proyecto'),
        ('last_biometric_sample', 'Muestreo Biológico (Legado)')
    ], string='Lógica de Cómputo')
    
    # Configuraciones dependientes del tipo
    target_model_id = fields.Many2one('ir.model', string='Modelo Relacional', help="Modelo de Odoo para el tipo Many2one")
    target_column_id = fields.Many2one('slide.project.form.composite.column', string='Columna a Sumar (Para Sumatoria Vertical)')
    domain = fields.Char(string='Dominio', help="Ej: [('sale_ok', '=', True)]")
    
    option_ids = fields.One2many('slide.project.form.field.option', 'field_id', string='Opciones (Lista)')
    column_ids = fields.One2many('slide.project.form.composite.column', 'field_id', string='Columnas (Tabla Compuesta)')

    @api.model
    def _auto_init(self):
        res = super()._auto_init()
        self.env.cr.execute("""
            UPDATE slide_project_form_field 
            SET is_computed = TRUE, compute_logic = 'last_project_update' 
            WHERE (name ILIKE '%Fecha de la %ltima Data%' OR name ILIKE '%Fecha de la %ltima%')
              AND (is_computed IS NOT TRUE OR compute_logic IS NULL OR compute_logic != 'last_project_update');
        """)
        return res

class SlideProjectFormFieldOption(models.Model):
    _name = 'slide.project.form.field.option'
    _description = 'Opción de Campo Desplegable'
    _order = 'sequence, id'

    field_id = fields.Many2one('slide.project.form.field', ondelete='cascade')
    column_id = fields.Many2one('slide.project.form.composite.column', ondelete='cascade')
    name = fields.Char(string='Nombre de la Opción', required=True)
    sequence = fields.Integer(default=10)

class SlideProjectFormCompositeColumn(models.Model):
    _name = 'slide.project.form.composite.column'
    _description = 'Columna de Tabla Compuesta'
    _order = 'sequence, id'

    field_id = fields.Many2one('slide.project.form.field', string='Campo Padre', required=True, ondelete='cascade')
    name = fields.Char(string='Encabezado', required=True)
    sequence = fields.Integer(default=10)
    column_type = fields.Selection([
        ('char', 'Texto Corto'),
        ('integer', 'Número Entero'),
        ('float', 'Número Decimal'),
        ('selection', 'Lista Desplegable'),
        ('many2one', 'Relación (Odoo)'),
        ('correlative_selection', 'Lista Vinculada (Otra Tabla)'),
        ('auto_sequence', 'Auto-Secuencia'),
        ('related', 'Campo Relacionado (Auto-completado)'),
        ('computed_sum_horizontal', 'Sumatoria Horizontal (Misma Fila)'),
        ('computed_multiply', 'Multiplicación (Col1 x Col2)')
    ], string='Tipo de Columna', required=True)
    
    target_model_id = fields.Many2one('ir.model', string='Modelo Relacional')
    parent_column_id = fields.Many2one('slide.project.form.composite.column', string='Columna Padre (Filtro)', help="Usado para dominios dependientes")
    dynamic_domain = fields.Char(string='Dominio Dinámico', help="Ej: [('product_tmpl_id', '=', {parent_value})]")
    
    sequence_format = fields.Char(string='Formato de Secuencia', help='Ejemplo: Act. {0}')
    
    allow_quick_create = fields.Boolean(string='Permitir crear Productos', help='Muestra un botón [+] para crear productos si no existen')
    is_hidden = fields.Boolean(string='Columna Oculta', help='Oculta la columna en la vista de la tabla (útil para campos técnicos o filtros internos)')
    related_field_name = fields.Char(string='Campo a Extraer', help='Ej: uom_id.name (para extraer la unidad de medida)')
    
    correlative_field_id = fields.Many2one('slide.project.form.field', string='Tabla Origen (Correlativa)', domain="[('field_type', '=', 'composite')]")
    correlative_column_id = fields.Many2one('slide.project.form.composite.column', string='Columna Origen (Correlativa)', domain="[('field_id', '=', correlative_field_id)]")
    
    multiply_col1_id = fields.Many2one(
        'slide.project.form.composite.column', 
        string='Primera Columna (Col1)', 
        domain="[('field_id', '=', field_id), ('id', '!=', id)]",
        help="Primera columna a multiplicar (ej. Cantidad)"
    )
    multiply_col2_id = fields.Many2one(
        'slide.project.form.composite.column', 
        string='Segunda Columna (Col2)', 
        domain="[('field_id', '=', field_id), ('id', '!=', id)]",
        help="Segunda columna a multiplicar (ej. Costo Unitario)"
    )
    
    required = fields.Boolean(string='Obligatorio', default=False)
    option_ids = fields.One2many('slide.project.form.field.option', 'column_id', string='Opciones (Lista)')

    def _auto_init(self):
        res = super()._auto_init()
        try:
            # 1. Columnas de Total en tablas de Desglose de Gastos o con Costo/Precio -> computed_multiply
            self._cr.execute("""
                UPDATE slide_project_form_composite_column c
                SET column_type = 'computed_multiply'
                FROM slide_project_form_field f
                WHERE c.field_id = f.id
                  AND LOWER(c.name) LIKE '%total%'
                  AND (
                      LOWER(f.name) LIKE '%gasto%'
                      OR LOWER(f.name) LIKE '%desglose%'
                      OR EXISTS (
                          SELECT 1 FROM slide_project_form_composite_column c2
                          WHERE c2.field_id = f.id
                            AND (LOWER(c2.name) LIKE '%costo%' OR LOWER(c2.name) LIKE '%precio%')
                      )
                  )
                  AND c.column_type != 'computed_multiply';
            """)
            # 2. Columnas Cantidad y Costo en Desglose de Gastos -> float
            self._cr.execute("""
                UPDATE slide_project_form_composite_column c
                SET column_type = 'float'
                FROM slide_project_form_field f
                WHERE c.field_id = f.id
                  AND (LOWER(c.name) LIKE '%cantidad%' OR LOWER(c.name) LIKE '%costo%' OR LOWER(c.name) LIKE '%precio%')
                  AND (LOWER(f.name) LIKE '%gasto%' OR LOWER(f.name) LIKE '%desglose%')
                  AND c.column_type NOT IN ('float', 'integer');
            """)
            # 3. Columnas de Total en tablas de Distribución / Presupuesto / Cronograma / Financiera -> computed_sum_horizontal
            self._cr.execute("""
                UPDATE slide_project_form_composite_column c
                SET column_type = 'computed_sum_horizontal'
                FROM slide_project_form_field f
                WHERE c.field_id = f.id
                  AND LOWER(c.name) LIKE '%total%'
                  AND (LOWER(f.name) LIKE '%distribuci%' OR LOWER(f.name) LIKE '%presupuesto%' OR LOWER(f.name) LIKE '%cronograma%' OR LOWER(f.name) LIKE '%financiera%')
                  AND c.column_type != 'computed_sum_horizontal';
            """)

            # 4. Asegurar que las tablas de Desglose de Gastos tengan la columna "Total" de tipo computed_multiply
            self._cr.execute("""
                INSERT INTO slide_project_form_composite_column (
                    name, field_id, column_type, sequence, required, create_uid, create_date, write_uid, write_date
                )
                SELECT 
                    'Total', f.id, 'computed_multiply', 60, false, 1, NOW(), 1, NOW()
                FROM slide_project_form_field f
                WHERE f.field_type = 'composite'
                  AND (LOWER(f.name) LIKE '%gasto%' OR LOWER(f.name) LIKE '%desglose%')
                  AND NOT EXISTS (
                      SELECT 1 FROM slide_project_form_composite_column c
                      WHERE c.field_id = f.id AND LOWER(c.name) LIKE '%total%'
                  );
            """)

            # 5. Asegurar que el campo "Cantidad total del Proyecto (Monto)" esté enlazado a la columna Total de Gastos
            self._cr.execute("""
                UPDATE slide_project_form_field tf
                SET target_column_id = tc.id
                FROM slide_project_form_field gf
                JOIN slide_project_form_composite_column tc 
                  ON tc.field_id = gf.id AND LOWER(tc.name) LIKE '%total%'
                WHERE tf.field_type = 'computed_sum_table'
                  AND (LOWER(tf.name) LIKE '%total%' OR LOWER(tf.name) LIKE '%monto%')
                  AND (LOWER(gf.name) LIKE '%gasto%' OR LOWER(gf.name) LIKE '%desglose%')
                  AND (
                      tf.target_column_id IS NULL
                      OR tf.target_column_id NOT IN (
                          SELECT id FROM slide_project_form_composite_column WHERE LOWER(name) LIKE '%total%'
                      )
                  );
            """)

            # 6. Vincular automáticamente multiply_col1_id y multiply_col2_id en columnas computed_multiply
            self._cr.execute("""
                UPDATE slide_project_form_composite_column mul_col
                SET multiply_col1_id = qty_col.id,
                    multiply_col2_id = cost_col.id
                FROM (
                    SELECT DISTINCT ON (field_id) field_id, id
                    FROM slide_project_form_composite_column
                    WHERE LOWER(name) LIKE '%cant%' OR LOWER(name) LIKE '%unidades%' OR LOWER(name) LIKE '%meta%'
                    ORDER BY field_id, sequence, id
                ) qty_col
                JOIN (
                    SELECT DISTINCT ON (field_id) field_id, id
                    FROM slide_project_form_composite_column
                    WHERE LOWER(name) LIKE '%costo%' OR LOWER(name) LIKE '%precio%' OR LOWER(name) LIKE '%unitario%'
                    ORDER BY field_id, sequence, id
                ) cost_col ON cost_col.field_id = qty_col.field_id
                WHERE mul_col.field_id = qty_col.field_id
                  AND mul_col.column_type = 'computed_multiply'
                  AND (mul_col.multiply_col1_id IS NULL OR mul_col.multiply_col2_id IS NULL);
            """)
        except Exception as e:
            _logger.warning("Fallo en auto-inicialización de slide.project.form.composite.column: %s", str(e))
        return res

# Modelos para Almacenar Respuestas

class SlideProjectFormValue(models.Model):
    _name = 'slide.project.form.value'
    _description = 'Respuesta del Formulario'

    project_id = fields.Many2one('slide.project', string='Proyecto', required=True, ondelete='cascade')
    field_id = fields.Many2one('slide.project.form.field', string='Definición de Campo', required=True, ondelete='cascade')
    
    # Valores dinámicos
    value_char = fields.Char(string='Texto')
    value_text = fields.Text(string='Texto Largo')
    value_integer = fields.Integer(string='Entero')
    value_float = fields.Float(string='Decimal')
    value_date = fields.Date(string='Fecha', compute='_compute_value_date', store=True, readonly=False, inverse='_inverse_value_date')
    value_boolean = fields.Boolean(string='Booleano')
    value_selection_id = fields.Many2one('slide.project.form.field.option', string='Selección')
    value_reference = fields.Reference(selection='_get_models', string='Referencia Many2one')
    
    # Correcciones
    is_approved = fields.Boolean(string='Aprobado', default=False)
    tutor_comment = fields.Text(string='Comentario')
    
    display_value = fields.Text(string='Respuesta', compute='_compute_display_value')

    @api.depends(
        'field_id.is_computed',
        'field_id.compute_logic',
        'project_id.write_date',
        'project_id.create_date',
        'project_id.form_value_ids.write_date',
        'project_id.composite_row_ids.write_date',
        'project_id.deliverable_ids.write_date'
    )
    def _compute_value_date(self):
        for rec in self:
            is_auto_field = (
                rec.field_id.field_type == 'date' and (
                    (rec.field_id.is_computed and rec.field_id.compute_logic in ('last_project_update', 'last_biometric_sample')) or
                    ('última data' in (rec.field_id.name or '').lower() or 'ultima data' in (rec.field_id.name or '').lower())
                )
            )
            if is_auto_field:
                latest_dt = False
                if rec.project_id:
                    dates = []
                    if rec.project_id.write_date:
                        dates.append(rec.project_id.write_date)
                    elif rec.project_id.create_date:
                        dates.append(rec.project_id.create_date)

                    other_vals = rec.project_id.form_value_ids.filtered(
                        lambda v: v.id != rec.id and not (v.field_id.is_computed and v.field_id.field_type == 'date')
                    )
                    for val in other_vals:
                        if val.write_date:
                            dates.append(val.write_date)
                        elif val.create_date:
                            dates.append(val.create_date)

                    for row in rec.project_id.composite_row_ids:
                        if row.write_date:
                            dates.append(row.write_date)
                        elif row.create_date:
                            dates.append(row.create_date)

                    for deliv in rec.project_id.deliverable_ids:
                        if deliv.write_date:
                            dates.append(deliv.write_date)
                        elif deliv.create_date:
                            dates.append(deliv.create_date)

                    if dates:
                        latest_dt = max(dates)

                if latest_dt:
                    rec.value_date = fields.Date.to_date(latest_dt)
                else:
                    rec.value_date = fields.Date.context_today(rec)
            elif not rec.value_date:
                rec.value_date = False

    def _inverse_value_date(self):
        # Permite la persistencia manual en campos tipo fecha no computados
        pass

    @api.depends('field_id.field_type', 'value_char', 'value_text', 'value_integer', 'value_float', 'value_selection_id', 'value_date')
    def _compute_display_value(self):
        for rec in self:
            f_type = rec.field_id.field_type
            if f_type == 'char':
                rec.display_value = rec.value_char or "(Sin Respuesta)"
            elif f_type == 'text':
                rec.display_value = rec.value_text or "(Sin Respuesta)"
            elif f_type == 'integer':
                rec.display_value = str(rec.value_integer) if rec.value_integer is not False and rec.value_integer is not None else "0"
            elif f_type in ('float', 'computed_sum_table'):
                if rec.value_char:
                    rec.display_value = rec.value_char
                else:
                    rec.display_value = str(rec.value_float) if rec.value_float is not False and rec.value_float is not None else "0.0"
            elif f_type == 'selection':
                rec.display_value = rec.value_selection_id.name if rec.value_selection_id else "(Sin Respuesta)"
            elif f_type == 'date':
                rec.display_value = str(rec.value_date) if rec.value_date else "(Sin Respuesta)"
            else:
                rec.display_value = "(Sin Respuesta)"

    @api.model
    def _get_models(self):
        models = self.env['ir.model'].search([])
        return [(model.model, model.name) for model in models]

class SlideProjectFormCompositeRow(models.Model):
    _name = 'slide.project.form.composite.row'
    _description = 'Fila de Tabla Compuesta'

    project_id = fields.Many2one('slide.project', string='Proyecto', required=True, ondelete='cascade')
    field_id = fields.Many2one('slide.project.form.field', string='Campo Tabla', required=True, ondelete='cascade')
    cell_ids = fields.One2many('slide.project.form.composite.cell', 'row_id', string='Celdas')
    
    # Correcciones
    is_approved = fields.Boolean(string='Aprobado', default=False)
    tutor_comment = fields.Text(string='Comentario')

    display_value = fields.Text(string='Resumen de Fila', compute='_compute_display_value')
    
    @api.depends('cell_ids', 'cell_ids.value_char', 'cell_ids.value_integer', 'cell_ids.value_float', 'cell_ids.value_selection_id')
    def _compute_display_value(self):
        for rec in self:
            cells = rec.cell_ids.sorted(key=lambda c: c.column_id.sequence)
            vals = []
            for cell in cells:
                vals.append(cell.display_value)
            rec.display_value = " | ".join([v for v in vals if v])

class SlideProjectFormCompositeCell(models.Model):
    _name = 'slide.project.form.composite.cell'
    _description = 'Celda de Tabla Compuesta'

    row_id = fields.Many2one('slide.project.form.composite.row', string='Fila', required=True, ondelete='cascade')
    column_id = fields.Many2one('slide.project.form.composite.column', string='Columna', required=True, ondelete='cascade')
    
    value_char = fields.Char(string='Texto')
    value_integer = fields.Integer(string='Entero')
    value_float = fields.Float(string='Decimal')
    value_selection_id = fields.Many2one('slide.project.form.field.option', string='Selección')
    value_reference = fields.Reference(selection='_get_models', string='Referencia Many2one')
    
    display_value = fields.Char(string='Valor a Mostrar', compute='_compute_display_value')

    @api.depends('column_id.column_type', 'value_char', 'value_integer', 'value_float', 'value_selection_id', 'value_reference')
    def _compute_display_value(self):
        for rec in self:
            c_type = rec.column_id.column_type
            if c_type in ['char', 'correlative_selection', 'related', 'auto_sequence', 'computed_sum_horizontal', 'computed_multiply']:
                rec.display_value = rec.value_char or ""
            elif c_type == 'integer':
                rec.display_value = str(rec.value_integer) if rec.value_integer else "0"
            elif c_type == 'float':
                rec.display_value = str(rec.value_float) if rec.value_float else "0.0"
            elif c_type == 'selection':
                rec.display_value = rec.value_selection_id.name if rec.value_selection_id else ""
            elif c_type == 'many2one':
                rec.display_value = rec.value_reference.display_name if rec.value_reference else ""
            else:
                rec.display_value = ""
                
    @api.model
    def _get_models(self):
        models = self.env['ir.model'].search([])
        return [(model.model, model.name) for model in models]
