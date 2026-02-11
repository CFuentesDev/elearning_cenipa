# -*- coding: utf-8 -*-
from odoo import http, _
from odoo.http import request
from odoo.addons.website_slides.controllers.main import WebsiteSlides
from odoo.exceptions import UserError

class WebsiteSlidesCustom(WebsiteSlides):
    
    @http.route(['/slides/slide/quiz/submit'], type='json', auth="public", website=True)
    def slide_quiz_submit(self, slide_id, answer_ids):

        #Verficamos la cantidad de intentos
        last_attempt = request.env['slide.quiz.attempt'].sudo().search([
            ('slide_id', '=', int(slide_id)),
            ('partner_id', '=', request.env.user.partner_id.id)
        ], order='attempt_number desc', limit=1)

        if last_attempt and last_attempt.attempt_number >= 3:
            raise UserError(_("Has alcanzado el límite máximo de 3 intentos permitidos para esta evaluación. Tu calificación actual es definitiva."))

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

            # --- NUEVA LÓGICA DE CALIFICACIONES ---
            # 1. Obtener la cantidad total de preguntas del quiz
            slide = request.env['slide.slide'].sudo().browse(int(slide_id))
            total_questions = len(slide.question_ids)
            
            # 2. Determinar la nota base según el número de intento
            if current_attempt_number == 1:
                base_score = 20.0
            elif current_attempt_number == 2:
                base_score = 17.0
            else:
                base_score = 15.0  
                
            # 3. Contar cuántas respuestas correctas tuvo en este envío
            correct_answers_count = len(selected_answers.filtered(lambda a: a.is_correct))
            
            # 4. Calcular la nota final proporcional
            final_grade = 0.0
            if total_questions > 0:
                final_grade = base_score * (correct_answers_count / total_questions)
                
            # 5. Guardar o actualizar la nota única del estudiante (Restricción 1 nota por quiz)
            grade_record = request.env['slide.quiz.grade'].sudo().search([
                ('slide_id', '=', int(slide_id)),
                ('partner_id', '=', request.env.user.partner_id.id)
            ], limit=1)
            
            if grade_record:
                grade_record.sudo().write({
                    'attempt_count': current_attempt_number,
                    'grade': final_grade
                })
            else:
                request.env['slide.quiz.grade'].sudo().create({
                    'slide_id': int(slide_id),
                    'partner_id': request.env.user.partner_id.id,
                    'attempt_count': current_attempt_number,
                    'grade': final_grade
                })
            # -----------------------------------------------
                
        return response
    
    @http.route('/slides/slide/<model("slide.slide"):slide>', type='http', auth="public", website=True, sitemap=True)
    def slide_view(self, slide, **kwargs):
        # 1. Verificamos si el contenido está bloqueado por nuestra lógica de secuencia
        if slide.is_locked_by_sequence:
            # Si está bloqueado, lo redirigimos a la página principal del curso
            return request.redirect('/slides/%s' % (slide.channel_id.id))
        
        # 2. Si no está bloqueado, dejamos pasar a la lógica original de Odoo
        return super(WebsiteSlidesCustom, self).slide_view(slide, **kwargs)