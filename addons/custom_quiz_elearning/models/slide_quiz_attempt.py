# -*- coding: utf-8 -*-
from odoo import models, fields, api

class SlideQuizAttempt(models.Model):
    _name = 'slide.quiz.attempt'
    _description = 'Intento de Quiz eLearning'
    _order = 'create_date desc'

    slide_id = fields.Many2one('slide.slide', string="Diapositiva", required=True, ondelete='cascade')
    partner_id = fields.Many2one('res.partner', string="Estudiante", required=True, ondelete='cascade')
    quiz_answer_id = fields.Many2one('slide.answer', string="Respuesta Seleccionada")
    is_correct = fields.Boolean(string="¿Correcto?", help="Indica si la respuesta fue la correcta", readonly=True)
    attempt_date = fields.Datetime(string="Fecha del Intento", default=fields.Datetime.now)
    text_value = fields.Text(string="Respuesta Seleccionada", compute='_compute_text_value', store=True)
    
    @api.depends('quiz_answer_id')
    def _compute_text_value(self):
        for record in self:
            record.text_value = record.quiz_answer_id.text_value
    
    # Nuevos Campos Solicitados
    channel_id = fields.Many2one('slide.channel', related='slide_id.channel_id', string="Curso", store=True, readonly=True)
    question_id = fields.Many2one('slide.question', related='quiz_answer_id.question_id', string="Pregunta", store=True, readonly=True)
    attempt_number = fields.Integer(string="Número de Intento", default=1)

    # Campo opcional para facilitar agrupaciones
    slide_partner_id = fields.Many2one('slide.slide.partner', string="Registro de Curso del Usuario")