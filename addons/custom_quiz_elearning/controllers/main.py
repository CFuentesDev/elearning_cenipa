# -*- coding: utf-8 -*-
from odoo import http, _
from odoo.http import request
from odoo.addons.website_slides.controllers.main import WebsiteSlides

class WebsiteSlidesCustom(WebsiteSlides):
    
    @http.route(['/slides/slide/quiz/submit'], type='json', auth="public", website=True)
    def slide_quiz_submit(self, slide_id, answer_ids):
        # 1. Ejecutar la lógica original de Odoo
        response = super(WebsiteSlidesCustom, self).slide_quiz_submit(slide_id, answer_ids)
        
        # 2. Interceptar y guardar si la respuesta fue procesada exitosamente
        if response and response.get('answers'):
            # Odoo 15 usa 'slide.answer' (verificado en código fuente)
            # Convertimos answer_ids a recordset para obtener info de cada respuesta
            selected_answers = request.env['slide.answer'].sudo().browse(answer_ids)
            
            # Calcular el número de intento actual
            # Buscamos cuántos intentos previos existen para este usuario y diapositiva
            previous_attempts_count = request.env['slide.quiz.attempt'].sudo().search([
                ('slide_id', '=', int(slide_id)),
                ('partner_id', '=', request.env.user.partner_id.id)
            ], order='attempt_number desc', limit=1)
            
            current_attempt_number = (previous_attempts_count.attempt_number + 1) if previous_attempts_count else 1

            # Buscar el registro de progreso del usuario (slide.slide.partner)
            slide_partner = request.env['slide.slide.partner'].sudo().search([
                ('slide_id', '=', int(slide_id)),
                ('partner_id', '=', request.env.user.partner_id.id)
            ], limit=1)

            for answer in selected_answers:
                request.env['slide.quiz.attempt'].sudo().create({
                    'slide_id': int(slide_id),
                    'partner_id': request.env.user.partner_id.id,
                    'slide_partner_id': slide_partner.id if slide_partner else False,
                    'quiz_answer_id': answer.id,
                    'is_correct': answer.is_correct,
                    'attempt_number': current_attempt_number,
                })
                
        return response