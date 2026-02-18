# -*- coding: utf-8 -*-
from odoo import http, fields, _
from odoo.http import request
from odoo.addons.website_slides.controllers.main import WebsiteSlides
from odoo.exceptions import UserError

class WebsiteSlidesCustom(WebsiteSlides):
    
    @http.route(['/slides/slide/quiz/submit'], type='json', auth="public", website=True)
    def slide_quiz_submit(self, slide_id, answer_ids):
        
        # ==========================================================
        # 1. EL PORTERO (SEGURIDAD DE INTENTOS)
        # ==========================================================
        # Verificamos el historial ANTES de dejar pasar la respuesta.
        last_attempt = request.env['slide.quiz.attempt'].sudo().search([
            ('slide_id', '=', int(slide_id)),
            ('partner_id', '=', request.env.user.partner_id.id)
        ], order='attempt_number desc', limit=1)

        # Si el usuario YA tiene 3 intentos registrados, no dejamos pasar este cuarto clic.
        if last_attempt and last_attempt.attempt_number >= 3:
             raise UserError(_("Has alcanzado el límite máximo de 3 intentos permitidos para esta evaluación. Tu calificación actual es definitiva."))

        # ==========================================================
        # 2. LÓGICA ORIGINAL DE ODOO (Procesar respuestas)
        # ==========================================================
        response = super(WebsiteSlidesCustom, self).slide_quiz_submit(slide_id, answer_ids)
        

        # ==========================================================
        # 3. TU LÓGICA PERSONALIZADA (Guardar y Calificar)
        # ==========================================================
        if response and response.get('answers'):
            selected_answers = request.env['slide.answer'].sudo().browse(answer_ids)
            current_attempt_number = (last_attempt.attempt_number + 1) if last_attempt else 1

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
            
            slide = request.env['slide.slide'].sudo().browse(int(slide_id))
            total_questions = len(slide.question_ids)
            
            if current_attempt_number == 1:
                base_score = 20.0
            elif current_attempt_number == 2:
                base_score = 17.0
            else:
                base_score = 15.0 
                
            correct_answers_count = len(selected_answers.filtered(lambda a: a.is_correct))
            final_grade = 0.0
            if total_questions > 0:
                final_grade = base_score * (correct_answers_count / total_questions)
                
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

            # ==========================================================
            # 4. CORRECCIÓN DEL ERROR JAVASCRIPT (RANK PROGRESS)
            # ==========================================================
            response['rank_progress'] = {
                'previous_rank': {
                    'lower_bound': 0,
                    'upper_bound': 0,
                    'motivational': False,
                    'progress': 0 
                },
                'new_rank': {
                    'karma': 0,
                    'lower_bound': 0,
                    'progress': 0
                },
                'current_rank': {
                    'lower_bound': 0,
                    'upper_bound': 0,
                    'motivational': False,
                    'progress': 0
                },
                'last_rank': True,
                'level_up': False,
                'description': 'Completado'
            }
            
            response['quizKarmaWon'] = 0
            response['quizKarmaGain'] = 0


            # ==========================================================
            # 5. CIERRE FORZADO DEL CICLO (Solo al 3er Intento)
            # ==========================================================
            if current_attempt_number >= 3:
                if slide_partner:
                    slide_partner.sudo().write({'completed': True})
                
                response['completed'] = True

        return response
    
    @http.route('/slides/slide/<model("slide.slide"):slide>', type='http', auth="public", website=True, sitemap=True)
    def slide_view(self, slide, **kwargs):
        # 1. Verificamos si el contenido está bloqueado por nuestra lógica de secuencia
        if slide.is_locked_by_sequence:
            # Si está bloqueado, lo redirigimos a la página principal del curso
            return request.redirect('/slides/%s' % (slide.channel_id.id))
        
        # 2. Si no está bloqueado, dejamos pasar a la lógica original de Odoo
        return super(WebsiteSlidesCustom, self).slide_view(slide, **kwargs)