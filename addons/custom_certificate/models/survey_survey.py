# -*- coding: utf-8 -*-

from odoo import models, fields


class CustomSurvey(models.Model):
    _inherit = 'survey.survey'

    # Extend the selection field 'certification_report_layout' to add our new custom template option.
    certification_report_layout = fields.Selection(selection_add=[
        ('custom_1', 'Plantilla Personalizada'),
        ('custom_2', 'Taller Formativo Ordenamiento Pesquero'),
        ('custom_3', 'Certificaciones Contenido'),
        ('custom_4', 'Certificación Curso'),
    ])