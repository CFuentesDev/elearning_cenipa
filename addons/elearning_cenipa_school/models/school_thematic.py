# -*- coding: utf-8 -*-
from odoo import models, fields, api


class CenipaSchoolThematicLine(models.Model):
    _name = 'cenipa.school.thematic.line'
    _description = 'Línea Temática Escolar'
    _order = 'name asc, id asc'

    name = fields.Char(string='Nombre de la Línea Temática', required=True)
    code = fields.Char(string='Código')
    description = fields.Text(string='Descripción')
    active = fields.Boolean(string='Activo', default=True)
    topic_ids = fields.One2many(
        'cenipa.school.thematic.topic',
        'thematic_line_id',
        string='Temas (Visitas)',
    )
    topic_count = fields.Integer(
        string='Cantidad de Temas',
        compute='_compute_topic_count',
        store=True,
    )

    @api.depends('topic_ids')
    def _compute_topic_count(self):
        for line in self:
            line.topic_count = len(line.topic_ids)


class CenipaSchoolThematicTopic(models.Model):
    _name = 'cenipa.school.thematic.topic'
    _description = 'Tema de Línea Temática Escolar'
    _order = 'sequence asc, id asc'

    thematic_line_id = fields.Many2one(
        'cenipa.school.thematic.line',
        string='Línea Temática',
        required=True,
        ondelete='cascade',
    )
    sequence = fields.Integer(string='Orden / Visita Nº', default=10)
    name = fields.Char(string='Nombre del Tema', required=True)
    description = fields.Text(string='Contenido / Objetivos del Tema')
