# -*- coding: utf-8 -*-
from odoo import models, fields, api, exceptions, _


class SlideGradeActaLine(models.Model):
    _name = 'slide.grade.acta.line'
    _description = 'Línea de Acta de Calificaciones'
    _order = 'sequence asc, id asc'

    acta_id = fields.Many2one(
        'slide.grade.acta',
        string="Acta de Calificaciones",
        required=True,
        ondelete='cascade',
        index=True,
    )
    sequence = fields.Integer(
        string="Nº",
        default=1,
    )
    partner_id = fields.Many2one(
        'res.partner',
        string="Participante",
        index=True,
    )
    state_id = fields.Many2one(
        'res.country.state',
        string="Estado",
        index=True,
    )
    ci = fields.Char(
        string="C.I.",
        help="Cédula de Identidad del Estudiante",
    )
    last_name = fields.Char(
        string="Apellidos",
        required=True,
    )
    first_name = fields.Char(
        string="Nombres",
        required=True,
    )
    grade_num = fields.Float(
        string="Nota Definitiva (en números)",
        digits=(4, 0),
        default=0.0,
    )
    grade_words = fields.Char(
        string="Nota Definitiva (en letras)",
    )
    status = fields.Selection([
        ('approved', 'Aprobado'),
        ('failed', 'Reprobado'),
        ('attendance_loss', 'Pérdida por Inasistencias'),
        ('withdrawn', 'Retirado'),
    ], string="Condición", default='approved', required=True)

    @api.constrains('grade_num')
    def _check_grade_range(self):
        """Valida que la calificación esté en la escala reglamentaria (0 a 20 puntos)."""
        for line in self:
            if line.grade_num < 0.0 or line.grade_num > 20.0:
                raise exceptions.ValidationError(
                    _("La calificación debe estar comprendida entre 0 y 20 puntos (valor recibido: %s).") % line.grade_num
                )

    def _format_grade_words(self, rounded, status):
        """Retorna el texto de la nota omitiendo 'CERO' en inasistencias o retiros."""
        if status in ('attendance_loss', 'withdrawn') and rounded == 0:
            return ''
        return self.env['slide.grade.acta']._convert_grade_to_words(rounded)

    @api.model_create_multi
    def create(self, vals_list):
        acta_model = self.env['slide.grade.acta']
        for vals in vals_list:
            if vals.get('ci'):
                vals['ci'] = acta_model._format_ci_dots(vals['ci'])
            if vals.get('last_name'):
                vals['last_name'] = vals['last_name'].strip().upper()
            if vals.get('first_name'):
                vals['first_name'] = vals['first_name'].strip().upper()
            if vals.get('partner_id') and not vals.get('state_id'):
                partner = self.env['res.partner'].browse(vals['partner_id'])
                state_rec = acta_model._get_partner_state(partner)
                if state_rec:
                    vals['state_id'] = state_rec.id
            if 'grade_num' in vals and vals['grade_num'] is not None:
                rounded = acta_model._round_grade(vals['grade_num'])
                vals['grade_num'] = float(rounded)
                if not vals.get('grade_words'):
                    status = vals.get('status', 'approved')
                    vals['grade_words'] = self._format_grade_words(rounded, status)
        return super(SlideGradeActaLine, self).create(vals_list)

    def write(self, vals):
        acta_model = self.env['slide.grade.acta']
        if vals.get('ci'):
            vals['ci'] = acta_model._format_ci_dots(vals['ci'])
        if vals.get('last_name'):
            vals['last_name'] = vals['last_name'].strip().upper()
        if vals.get('first_name'):
            vals['first_name'] = vals['first_name'].strip().upper()
        if 'grade_num' in vals and vals['grade_num'] is not None:
            rounded = acta_model._round_grade(vals['grade_num'])
            vals['grade_num'] = float(rounded)
            if 'grade_words' not in vals:
                if 'status' in vals:
                    vals['grade_words'] = self._format_grade_words(rounded, vals['status'])
                else:
                    res = super(SlideGradeActaLine, self).write(vals)
                    for line in self:
                        super(SlideGradeActaLine, line).write({
                            'grade_words': line._format_grade_words(rounded, line.status),
                        })
                    return res
        return super(SlideGradeActaLine, self).write(vals)

    @api.onchange('grade_num')
    def _onchange_grade_num(self):
        acta_model = self.env['slide.grade.acta']
        for line in self:
            rounded = acta_model._round_grade(line.grade_num)
            line.grade_num = float(rounded)
            min_grade = line.acta_id.min_passing_grade or 10.0
            line.grade_words = line._format_grade_words(rounded, line.status)
            if line.status not in ('attendance_loss', 'withdrawn'):
                line.status = 'approved' if rounded >= min_grade else 'failed'

    @api.onchange('ci')
    def _onchange_ci(self):
        acta_model = self.env['slide.grade.acta']
        for line in self:
            if line.ci:
                line.ci = acta_model._format_ci_dots(line.ci)

    @api.onchange('last_name', 'first_name')
    def _onchange_names_upper(self):
        for line in self:
            if line.last_name:
                line.last_name = line.last_name.strip().upper()
            if line.first_name:
                line.first_name = line.first_name.strip().upper()

    @api.onchange('partner_id')
    def _onchange_partner_id(self):
        acta_model = self.env['slide.grade.acta']
        for line in self:
            if line.partner_id:
                ci, last_name, first_name = acta_model._extract_partner_name_ci(line.partner_id)
                line.ci = acta_model._format_ci_dots(ci)
                line.last_name = (last_name or '').strip().upper()
                line.first_name = (first_name or '').strip().upper()
                state_rec = acta_model._get_partner_state(line.partner_id)
                line.state_id = state_rec.id if state_rec else False
