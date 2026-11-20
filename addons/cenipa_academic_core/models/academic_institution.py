# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class AcademicCampus(models.Model):
    _name = 'academic.campus'
    _description = 'Sede / Núcleo / Campus Universitario'
    _inherit = ['mail.thread']
    _order = 'name'

    name = fields.Char(string='Nombre de la Sede', required=True, tracking=True)
    code = fields.Char(string='Código', required=True, tracking=True)
    country_id = fields.Many2one(
        'res.country',
        string='País',
        default=lambda self: self.env.ref('base.ve', raise_if_not_found=False),
    )
    state_id = fields.Many2one(
        'res.country.state',
        string='Estado',
        domain="[('country_id', '=?', country_id)]",
    )
    city = fields.Char(string='Ciudad / Localidad')
    address = fields.Text(string='Dirección')
    phone = fields.Char(string='Teléfono')
    email = fields.Char(string='Correo Institucional')
    active = fields.Boolean(default=True, tracking=True)

    _sql_constraints = [
        ('code_unique', 'unique(code)', 'El código de la sede debe ser único.'),
    ]


class AcademicFaculty(models.Model):
    _name = 'academic.faculty'
    _description = 'Facultad / Escuela / Coordinación Académica'
    _inherit = ['mail.thread']
    _order = 'name'

    name = fields.Char(string='Nombre', required=True, tracking=True)
    code = fields.Char(string='Código', required=True, tracking=True)
    campus_ids = fields.Many2many(
        'academic.campus',
        'academic_faculty_campus_rel',
        'faculty_id',
        'campus_id',
        string='Sedes donde opera',
    )
    coordinator_id = fields.Many2one('res.users', string='Coordinador(a) Responsable', tracking=True)
    description = fields.Text(string='Descripción')
    active = fields.Boolean(default=True, tracking=True)

    _sql_constraints = [
        ('code_unique', 'unique(code)', 'El código de la facultad o coordinación debe ser único.'),
    ]


class AcademicModality(models.Model):
    _name = 'academic.modality'
    _description = 'Modalidad de Estudio'
    _order = 'sequence, name'

    name = fields.Char(string='Modalidad', required=True)
    code = fields.Char(string='Código', required=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ('code_unique', 'unique(code)', 'El código de la modalidad debe ser único.'),
    ]


class AcademicLevel(models.Model):
    _name = 'academic.level'
    _description = 'Nivel Académico'
    _order = 'sequence, name'

    name = fields.Char(string='Nivel Académico', required=True)
    code = fields.Char(string='Código', required=True)
    sequence = fields.Integer(default=10)
    default_min_passing_grade = fields.Float(
        string='Nota Mínima Aprobatoria Sugerida',
        digits=(4, 2),
        default=10.0,
    )
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ('code_unique', 'unique(code)', 'El código del nivel académico debe ser único.'),
    ]


class AcademicGradingScale(models.Model):
    _name = 'academic.grading.scale'
    _description = 'Escala de Calificación'
    _order = 'name'

    name = fields.Char(string='Nombre de la Escala', required=True)
    code = fields.Char(string='Código', required=True)
    min_grade = fields.Float(string='Nota Mínima', digits=(4, 2), default=0.0, required=True)
    max_grade = fields.Float(string='Nota Máxima', digits=(4, 2), default=20.0, required=True)
    passing_grade = fields.Float(string='Nota Aprobatoria', digits=(4, 2), default=10.0, required=True)
    rounding_precision = fields.Integer(string='Decimales', default=2)
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ('code_unique', 'unique(code)', 'El código de la escala de calificación debe ser único.'),
    ]

    @api.constrains('min_grade', 'max_grade', 'passing_grade', 'rounding_precision')
    def _check_scale_bounds(self):
        for rec in self:
            if rec.min_grade >= rec.max_grade:
                raise ValidationError(_('La nota mínima debe ser estrictamente menor que la nota máxima.'))
            if not (rec.min_grade <= rec.passing_grade <= rec.max_grade):
                raise ValidationError(_('La nota aprobatoria debe estar comprendida entre la mínima y la máxima.'))
            if rec.rounding_precision < 0 or rec.rounding_precision > 4:
                raise ValidationError(_('Los decimales permitidos deben estar entre 0 y 4.'))

