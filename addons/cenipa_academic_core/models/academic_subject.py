# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class AcademicSubject(models.Model):
    _name = 'academic.subject'
    _description = 'Materia / Unidad Curricular'
    _inherit = ['mail.thread']
    _order = 'code, name'

    code = fields.Char(string='Código', required=True, index=True, tracking=True)
    name = fields.Char(string='Nombre de la Materia / U.C.', required=True, tracking=True)
    faculty_id = fields.Many2one('academic.faculty', string='Facultad / Coordinación')
    credits = fields.Integer(string='Unidades Crédito (UC)', default=2, required=True, tracking=True)
    theory_hours = fields.Float(string='Horas Teóricas', digits=(6, 2), default=16.0)
    practice_hours = fields.Float(string='Horas Prácticas', digits=(6, 2), default=16.0)
    total_hours = fields.Float(
        string='Total Horas Académicas',
        digits=(6, 2),
        compute='_compute_total_hours',
        store=True,
    )
    subject_type = fields.Selection(
        [
            ('mandatory', 'Obligatoria'),
            ('elective', 'Electiva'),
            ('practice', 'Práctica / Pasantía'),
            ('thesis', 'Proyecto / Trabajo de Grado'),
        ],
        string='Tipo de Materia',
        default='mandatory',
        required=True,
        tracking=True,
    )
    description = fields.Text(string='Sinopsis / Contenidos Mínimos')
    equivalence_ids = fields.One2many(
        'academic.subject.equivalence',
        'subject_id',
        string='Equivalencias',
    )
    active = fields.Boolean(default=True, tracking=True)

    _sql_constraints = [
        ('code_unique', 'unique(code)', 'El código de la materia debe ser único.'),
    ]

    @api.depends('theory_hours', 'practice_hours')
    def _compute_total_hours(self):
        for rec in self:
            rec.total_hours = (rec.theory_hours or 0.0) + (rec.practice_hours or 0.0)

    @api.constrains('credits', 'theory_hours', 'practice_hours')
    def _check_positive_metrics(self):
        for rec in self:
            if rec.credits < 0:
                raise ValidationError(_('Las Unidades Crédito no pueden ser negativas.'))
            if rec.theory_hours < 0 or rec.practice_hours < 0:
                raise ValidationError(_('Las horas académicas no pueden ser negativas.'))

    @api.depends('code', 'name')
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"[{rec.code}] {rec.name}" if rec.code else rec.name


class AcademicSubjectEquivalence(models.Model):
    _name = 'academic.subject.equivalence'
    _description = 'Equivalencia y Convalidación de Materias'
    _order = 'subject_id, equivalent_subject_id'

    subject_id = fields.Many2one(
        'academic.subject',
        string='Materia Origen',
        required=True,
        ondelete='cascade',
    )
    equivalent_subject_id = fields.Many2one(
        'academic.subject',
        string='Materia Equivalente',
        required=True,
        ondelete='cascade',
    )
    program_id = fields.Many2one(
        'academic.program',
        string='Aplicable al Programa',
        help='Dejar vacío si la equivalencia es válida para toda la institución.',
    )
    is_bidirectional = fields.Boolean(string='Equivalencia Bidireccional', default=True)
    notes = fields.Char(string='Observaciones / Resolución')
    active = fields.Boolean(default=True)

    @api.constrains('subject_id', 'equivalent_subject_id')
    def _check_distinct_subjects(self):
        for rec in self:
            if rec.subject_id == rec.equivalent_subject_id:
                raise ValidationError(_('Una materia no puede ser equivalente consigo misma.'))

