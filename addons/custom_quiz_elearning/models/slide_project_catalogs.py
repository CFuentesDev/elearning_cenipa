# -*- coding: utf-8 -*-
from odoo import models, fields

class CenipaPlanTransformation(models.Model):
    _name = 'cenipa.plan.transformation'
    _description = 'Transformación (Plan de la Patria)'

    name = fields.Char(string='Nombre', required=True)
    description = fields.Text(string='Descripción')

class CenipaPlanHistoricAxis(models.Model):
    _name = 'cenipa.plan.historic_axis'
    _description = 'Eje de Alineación Histórica'

    name = fields.Char(string='Nombre', required=True)
    transformation_id = fields.Many2one('cenipa.plan.transformation', string='Transformación Padre', required=True, ondelete='cascade')

class CenipaPlanStrategicLine(models.Model):
    _name = 'cenipa.plan.strategic_line'
    _description = 'Línea de Impulso Estratégica'

    name = fields.Char(string='Nombre', required=True)
    historic_axis_id = fields.Many2one('cenipa.plan.historic_axis', string='Eje Histórico Padre', required=True, ondelete='cascade')

class CenipaPlanActionFocus(models.Model):
    _name = 'cenipa.plan.action_focus'
    _description = 'Foco de Acción'

    name = fields.Char(string='Nombre', required=True)
    strategic_line_id = fields.Many2one('cenipa.plan.strategic_line', string='Línea Estratégica Padre', required=True, ondelete='cascade')
