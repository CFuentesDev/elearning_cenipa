# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError


class CenipaSchoolGradeCatalog(models.Model):
    _name = 'cenipa.school.grade.catalog'
    _description = 'Catálogo de Grados / Años Escolares'
    _order = 'sequence asc, id asc'

    name = fields.Char(string='Nombre del Grado / Año', required=True)
    sequence = fields.Integer(string='Secuencia', default=10)
    level = fields.Selection([
        ('primary', 'Primaria'),
        ('secondary', 'Bachillerato'),
    ], string='Nivel Educativo', required=True, default='primary')
    active = fields.Boolean(string='Activo', default=True)


class CenipaSchoolGrade(models.Model):
    _name = 'cenipa.school.grade'
    _description = 'Grado / Sección Escolar'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'school_id asc, sequence asc, section asc, id asc'

    _sql_constraints = [
        (
            'unique_school_grade_section',
            'unique(school_id, grade_catalog_id, section)',
            'Ya existe este grado y sección registrado en la escuela seleccionada.',
        ),
    ]

    school_id = fields.Many2one(
        'cenipa.school',
        string='Escuela',
        required=True,
        ondelete='cascade',
        index=True,
    )
    school_level_type = fields.Selection(
        related='school_id.school_level_type',
        string='Tipo de Plantel',
        readonly=True,
    )
    grade_catalog_id = fields.Many2one(
        'cenipa.school.grade.catalog',
        string='Grado / Año',
        required=True,
        ondelete='restrict',
        tracking=True,
    )
    sequence = fields.Integer(
        related='grade_catalog_id.sequence',
        store=True,
    )
    section = fields.Char(
        string='Sección',
        required=True,
        default='A',
        help='Identificador de sección (ej. A, B, C, Mañana) para distinguir varios grupos del mismo grado.',
        tracking=True,
    )
    name = fields.Char(
        string='Grado y Sección',
        compute='_compute_name',
        store=True,
    )
    teacher_name = fields.Char(
        string='Profesor / Orientador',
        required=True,
        tracking=True,
    )

    student_ids = fields.One2many(
        'cenipa.school.student',
        'grade_id',
        string='Listado de Alumnos',
    )
    boys_count = fields.Integer(
        string='Número de Niños',
        compute='_compute_student_counts',
        store=True,
    )
    girls_count = fields.Integer(
        string='Número de Niñas',
        compute='_compute_student_counts',
        store=True,
    )
    students_count = fields.Integer(
        string='Cantidad de Alumnos',
        compute='_compute_student_counts',
        store=True,
    )

    thematic_line_id = fields.Many2one(
        'cenipa.school.thematic.line',
        string='Línea Temática',
        tracking=True,
    )
    first_visit_date = fields.Date(
        string='Fecha de Primera Visita',
        tracking=True,
    )
    visit_ids = fields.One2many(
        'cenipa.school.visit',
        'grade_id',
        string='Visitas Programadas',
    )
    visit_count = fields.Integer(
        string='Total Visitas',
        compute='_compute_visit_status',
        store=True,
    )
    pending_visits_count = fields.Integer(
        string='Visitas Pendientes',
        compute='_compute_visit_status',
        store=True,
    )
    has_pending_visits = fields.Boolean(
        string='Tiene Visitas Pendientes',
        compute='_compute_visit_status',
        store=True,
    )
    next_visit_date = fields.Date(
        string='Fecha de Próxima Visita',
        compute='_compute_visit_status',
        store=True,
    )
    visit_status_label = fields.Char(
        string='Estado de Visitas',
        compute='_compute_visit_status',
        store=True,
    )

    @api.depends('grade_catalog_id.name', 'section')
    def _compute_name(self):
        for grade in self:
            base_name = grade.grade_catalog_id.name or _('Grado')
            sec = (grade.section or '').strip()
            grade.name = f'{base_name} - Sección {sec}' if sec else base_name

    @api.depends('student_ids.gender')
    def _compute_student_counts(self):
        for grade in self:
            boys = len(grade.student_ids.filtered(lambda s: s.gender == 'male'))
            girls = len(grade.student_ids.filtered(lambda s: s.gender == 'female'))
            grade.boys_count = boys
            grade.girls_count = girls
            grade.students_count = boys + girls

    @api.depends('visit_ids.state', 'visit_ids.scheduled_date', 'visit_ids.sequence')
    def _compute_visit_status(self):
        for grade in self:
            visits = grade.visit_ids
            pending = visits.filtered(lambda v: v.state == 'pending').sorted(key=lambda v: (v.sequence, v.id))
            grade.visit_count = len(visits)
            grade.pending_visits_count = len(pending)
            grade.has_pending_visits = bool(pending)
            grade.next_visit_date = pending[0].scheduled_date if pending else False
            if not visits:
                grade.visit_status_label = 'Sin línea temática'
            elif pending:
                grade.visit_status_label = f'{len(pending)} visita(s) pendiente(s)'
            else:
                grade.visit_status_label = 'Completado'

    @api.constrains('school_id', 'grade_catalog_id')
    def _check_grade_level_matches_school(self):
        for grade in self:
            if not grade.school_id or not grade.grade_catalog_id:
                continue
            school_type = grade.school_id.school_level_type
            grade_level = grade.grade_catalog_id.level
            if school_type == 'primary' and grade_level != 'primary':
                raise ValidationError(_('Esta escuela es de Primaria; no puede asignarle un grado de Bachillerato.'))
            if school_type == 'secondary' and grade_level != 'secondary':
                raise ValidationError(_('Esta escuela es de Bachillerato; no puede asignarle un grado de Primaria.'))

    def _sync_visits_from_thematic_line(self):
        """Genera las visitas pendientes según los temas de la línea temática seleccionada."""
        Visit = self.env['cenipa.school.visit']
        for grade in self:
            if not grade.thematic_line_id:
                continue
            done_visits = grade.visit_ids.filtered(lambda v: v.state == 'done')
            if done_visits:
                raise UserError(
                    _('No se puede cambiar la línea temática del grado "%s" porque ya tiene visitas confirmadas.')
                    % grade.name
                )
            # Eleva sudo() porque el facilitador no tiene permiso de borrado directo en visitas,
            # pero ya se validó arriba que no existan visitas confirmadas.
            grade.visit_ids.filtered(lambda v: v.state == 'pending').sudo().unlink()
            topics = grade.thematic_line_id.topic_ids.sorted(key=lambda t: (t.sequence, t.id))
            if not topics:
                raise ValidationError(
                    _('La línea temática "%s" no tiene temas configurados.') % grade.thematic_line_id.name
                )
            for idx, topic in enumerate(topics, start=1):
                Visit.create({
                    'grade_id': grade.id,
                    'topic_id': topic.id,
                    'sequence': idx * 10,
                    'name': topic.name,
                    'state': 'pending',
                    'scheduled_date': grade.first_visit_date if idx == 1 else False,
                })

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('section'):
                vals['section'] = vals['section'].strip().upper()
        grades = super(CenipaSchoolGrade, self).create(vals_list)
        for grade in grades:
            if grade.thematic_line_id:
                grade._sync_visits_from_thematic_line()
        return grades

    def write(self, vals):
        if vals.get('section'):
            vals['section'] = vals['section'].strip().upper()
        res = super(CenipaSchoolGrade, self).write(vals)
        if 'thematic_line_id' in vals:
            self._sync_visits_from_thematic_line()
        elif 'first_visit_date' in vals:
            for grade in self:
                first_pending = grade.visit_ids.filtered(lambda v: v.state == 'pending').sorted(key=lambda v: (v.sequence, v.id))[:1]
                if first_pending and not grade.visit_ids.filtered(lambda v: v.state == 'done'):
                    first_pending.scheduled_date = grade.first_visit_date
        return res

    def action_view_students(self):
        self.ensure_one()
        return {
            'name': _('Alumnos de %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'cenipa.school.student',
            'view_mode': 'tree',
            'domain': [('grade_id', '=', self.id)],
            'context': {'default_grade_id': self.id},
        }


class CenipaSchoolStudent(models.Model):
    _name = 'cenipa.school.student'
    _description = 'Alumno de Grado Escolar'
    _order = 'name asc, id asc'

    grade_id = fields.Many2one(
        'cenipa.school.grade',
        string='Grado / Sección',
        required=True,
        ondelete='cascade',
        index=True,
    )
    name = fields.Char(string='Nombre y Apellido', required=True)
    id_number = fields.Char(string='Cédula / Identificación Escolar')
    gender = fields.Selection([
        ('male', 'Niño'),
        ('female', 'Niña'),
    ], string='Género', required=True)
