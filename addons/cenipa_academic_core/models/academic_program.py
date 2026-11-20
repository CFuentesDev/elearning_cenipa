# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError

from ..services.curriculum_validator import (
    CurriculumNode,
    validate_curriculum_graph,
    validate_term_ordering,
)


class AcademicProgram(models.Model):
    _name = 'academic.program'
    _description = 'Programa Académico / Carrera / Diplomado'
    _inherit = ['mail.thread']
    _order = 'code, name'

    code = fields.Char(string='Código', required=True, index=True, tracking=True)
    name = fields.Char(string='Nombre del Programa', required=True, tracking=True)
    faculty_id = fields.Many2one('academic.faculty', string='Facultad / Coordinación', required=True, tracking=True)
    level_id = fields.Many2one('academic.level', string='Nivel Académico', required=True, tracking=True)
    modality_ids = fields.Many2many(
        'academic.modality',
        'academic_program_modality_rel',
        'program_id',
        'modality_id',
        string='Modalidades Permitidas',
    )
    campus_ids = fields.Many2many(
        'academic.campus',
        'academic_program_campus_rel',
        'program_id',
        'campus_id',
        string='Sedes Autorizadas',
    )
    grading_scale_id = fields.Many2one(
        'academic.grading.scale',
        string='Escala de Calificación',
        required=True,
        tracking=True,
    )
    min_passing_grade = fields.Float(
        string='Nota Mínima Aprobatoria',
        digits=(4, 2),
        default=10.0,
        required=True,
        tracking=True,
    )
    total_required_credits = fields.Integer(
        string='UC Requeridas para Egreso',
        default=0,
        help='Total mínimo de Unidades Crédito aprobadas exigidas para optar al egreso.',
    )
    curriculum_ids = fields.One2many('academic.curriculum', 'program_id', string='Planes de Estudio (Pensum)')
    active_curriculum_id = fields.Many2one(
        'academic.curriculum',
        string='Pensum Vigente',
        compute='_compute_active_curriculum',
    )
    description = fields.Text(string='Perfil de Egreso / Descripción')
    active = fields.Boolean(default=True, tracking=True)

    _sql_constraints = [
        ('code_unique', 'unique(code)', 'El código del programa académico debe ser único.'),
    ]

    @api.onchange('level_id', 'grading_scale_id')
    def _onchange_defaults_from_level_and_scale(self):
        for rec in self:
            if rec.grading_scale_id:
                rec.min_passing_grade = rec.grading_scale_id.passing_grade
            elif rec.level_id:
                rec.min_passing_grade = rec.level_id.default_min_passing_grade

    @api.depends('curriculum_ids.state')
    def _compute_active_curriculum(self):
        for rec in self:
            active_curricula = rec.curriculum_ids.filtered(lambda c: c.state == 'active')
            rec.active_curriculum_id = active_curricula[:1]

    @api.constrains('min_passing_grade', 'grading_scale_id', 'total_required_credits')
    def _check_program_rules(self):
        for rec in self:
            if rec.total_required_credits < 0:
                raise ValidationError(_('Las UC requeridas para egreso no pueden ser negativas.'))
            scale = rec.grading_scale_id
            if scale and not (scale.min_grade <= rec.min_passing_grade <= scale.max_grade):
                raise ValidationError(
                    _('La nota mínima aprobatoria del programa debe estar dentro de la escala seleccionada.')
                )

    @api.depends('code', 'name')
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"[{rec.code}] {rec.name}" if rec.code else rec.name


class AcademicCurriculum(models.Model):
    _name = 'academic.curriculum'
    _description = 'Plan de Estudios / Pensum Versionado'
    _inherit = ['mail.thread']
    _order = 'program_id, version desc'

    name = fields.Char(string='Nombre del Pensum', required=True, tracking=True)
    code = fields.Char(string='Código de Pensum', required=True, tracking=True)
    program_id = fields.Many2one(
        'academic.program',
        string='Programa Académico',
        required=True,
        ondelete='cascade',
        tracking=True,
    )
    version = fields.Char(string='Versión', default='1.0', required=True, tracking=True)
    effective_date = fields.Date(string='Fecha de Vigencia', default=fields.Date.context_today)
    state = fields.Selection(
        [
            ('draft', 'Borrador'),
            ('active', 'Vigente'),
            ('archived', 'Histórico / Archivado'),
        ],
        string='Estado',
        default='draft',
        required=True,
        tracking=True,
    )
    line_ids = fields.One2many('academic.curriculum.line', 'curriculum_id', string='Materias del Pensum')
    total_credits = fields.Integer(
        string='Total UC del Pensum',
        compute='_compute_totals',
        store=True,
    )
    total_subjects = fields.Integer(
        string='Total Materias',
        compute='_compute_totals',
        store=True,
    )
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ('code_unique', 'unique(code)', 'El código de versión de pensum debe ser único.'),
    ]

    @api.depends('line_ids', 'line_ids.credits')
    def _compute_totals(self):
        for rec in self:
            rec.total_subjects = len(rec.line_ids)
            rec.total_credits = sum(rec.line_ids.mapped('credits'))

    def _validate_structure(self):
        """Ejecuta validación de grafo de prelaciones y coherencia de tramos vía servicio puro."""
        for rec in self:
            nodes = [
                CurriculumNode(
                    node_id=line.id,
                    label=line.subject_id.display_name or line.subject_id.name or str(line.id),
                    term_number=line.term_number,
                    prerequisite_ids=tuple(line.prerequisite_ids.ids),
                    corequisite_ids=tuple(line.corequisite_ids.ids),
                )
                for line in rec.line_ids
            ]
            try:
                validate_curriculum_graph(nodes)
                validate_term_ordering(nodes)
            except ValueError as exc:
                raise ValidationError(str(exc)) from exc

    def action_activate(self):
        for rec in self:
            if not rec.line_ids:
                raise ValidationError(_('No se puede activar un pensum sin materias configuradas.'))
            rec._validate_structure()
            rec.state = 'active'

    def action_archive_curriculum(self):
        self.write({'state': 'archived'})

    def action_draft(self):
        self.write({'state': 'draft'})


class AcademicCurriculumLine(models.Model):
    _name = 'academic.curriculum.line'
    _description = 'Línea de Pensum (Materia en Plan de Estudio)'
    _order = 'curriculum_id, term_number, sequence, id'

    curriculum_id = fields.Many2one(
        'academic.curriculum',
        string='Pensum',
        required=True,
        ondelete='cascade',
        index=True,
    )
    subject_id = fields.Many2one(
        'academic.subject',
        string='Materia / Unidad Curricular',
        required=True,
        ondelete='restrict',
    )
    term_number = fields.Integer(
        string='Tramo / Semestre',
        default=1,
        required=True,
        help='Orden cronológico del tramo o semestre dentro de la malla.',
    )
    sequence = fields.Integer(string='Orden', default=10)
    subject_type = fields.Selection(
        related='subject_id.subject_type',
        string='Tipo',
        readonly=True,
        store=True,
    )
    credits = fields.Integer(
        related='subject_id.credits',
        string='UC',
        readonly=True,
        store=True,
    )
    total_hours = fields.Float(
        related='subject_id.total_hours',
        string='Horas',
        readonly=True,
    )
    is_mandatory = fields.Boolean(string='Obligatoria en este Pensum', default=True)
    prerequisite_ids = fields.Many2many(
        'academic.curriculum.line',
        'academic_curriculum_line_prereq_rel',
        'line_id',
        'prereq_line_id',
        string='Prerrequisitos',
        domain="[('curriculum_id', '=', curriculum_id), ('id', '!=', id)]",
    )
    corequisite_ids = fields.Many2many(
        'academic.curriculum.line',
        'academic_curriculum_line_coreq_rel',
        'line_id',
        'coreq_line_id',
        string='Correquisitos',
        domain="[('curriculum_id', '=', curriculum_id), ('id', '!=', id)]",
    )

    _sql_constraints = [
        (
            'unique_subject_per_curriculum',
            'unique(curriculum_id, subject_id)',
            'Una materia solo puede aparecer una vez en el mismo pensum.',
        ),
    ]

    @api.depends('subject_id', 'term_number')
    def _compute_display_name(self):
        for rec in self:
            subj = rec.subject_id.display_name if rec.subject_id else _('Nueva Línea')
            rec.display_name = f"T{rec.term_number} · {subj}"

    @api.constrains('term_number', 'prerequisite_ids', 'corequisite_ids', 'curriculum_id')
    def _check_curriculum_rules(self):
        for rec in self:
            if rec.term_number < 1:
                raise ValidationError(_('El número de tramo o semestre debe ser mayor o igual a 1.'))
            foreign = (rec.prerequisite_ids | rec.corequisite_ids).filtered(
                lambda dep: dep.curriculum_id != rec.curriculum_id
            )
            if foreign:
                raise ValidationError(_('Todas las prelaciones deben pertenecer al mismo plan de estudios.'))
        self.mapped('curriculum_id')._validate_structure()

