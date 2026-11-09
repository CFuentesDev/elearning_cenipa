# -*- coding: utf-8 -*-
from odoo import models, fields, api, _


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
        digits=(4, 2),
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

    @api.onchange('grade_num')
    def _onchange_grade_num(self):
        for line in self:
            min_grade = line.acta_id.min_passing_grade or 10.0
            if line.acta_id:
                line.grade_words = line.acta_id._convert_grade_to_words(line.grade_num)
            if line.status not in ('attendance_loss', 'withdrawn'):
                line.status = 'approved' if line.grade_num >= min_grade else 'failed'

    @api.onchange('partner_id')
    def _onchange_partner_id(self):
        for line in self:
            if line.partner_id and line.acta_id:
                ci, last_name, first_name = line.acta_id._extract_partner_name_ci(line.partner_id)
                line.ci = ci
                line.last_name = last_name
                line.first_name = first_name
