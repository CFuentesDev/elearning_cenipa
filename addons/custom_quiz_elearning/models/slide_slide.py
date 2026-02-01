# -*- coding: utf-8 -*-
from odoo import models, fields

class Slide(models.Model):
    _inherit = 'slide.slide'

    quiz_attempt_ids = fields.One2many('slide.quiz.attempt', 'slide_id', string="Historial de Intentos")
