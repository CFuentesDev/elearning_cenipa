# -*- coding: utf-8 -*-
import base64
import logging
import werkzeug.urls
from odoo import http, fields, _
from odoo.http import request
from odoo.addons.website_slides.controllers.main import WebsiteSlides
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

class WebsiteSlidesCustom(WebsiteSlides):
    
    @http.route(['/slides/slide/quiz/submit'], type='json', auth="public", website=True)
    def slide_quiz_submit(self, slide_id, answer_ids):
        # 0. GATEKEEPER DE FICHA DEL ESTUDIANTE
        user = request.env.user
        if user and not user._is_public() and not user.has_group('base.group_user'):
            partner = user.partner_id
            if hasattr(partner, 'is_student_profile_completed') and not partner.is_student_profile_completed:
                raise UserError(_("Debes completar tu Ficha de Estudiante antes de presentar evaluaciones."))

        # Usamos el entorno de Superusuario para evitar CUALQUIER error de acceso de Odoo
        env_sudo = request.env(su=True)
        user_partner_id = request.env.user.partner_id.id
        slide_id_int = int(slide_id)

        # 1. EL PORTERO
        last_attempt = env_sudo['slide.quiz.attempt'].search([
            ('slide_id', '=', slide_id_int),
            ('partner_id', '=', user_partner_id)
        ], order='attempt_number desc', limit=1)

        if last_attempt and last_attempt.attempt_number >= 3:
             raise UserError(_("Has alcanzado el límite máximo de 3 intentos."))

        # 2. Lógica Original de Odoo
        response = super(WebsiteSlidesCustom, self).slide_quiz_submit(slide_id, answer_ids)
        
        # 3. Interceptar y Guardar
        if response and response.get('answers'):
            selected_answers = env_sudo['slide.answer'].browse(answer_ids)
            current_attempt_number = (last_attempt.attempt_number + 1) if last_attempt else 1

            slide_partner = env_sudo['slide.slide.partner'].search([
                ('slide_id', '=', slide_id_int),
                ('partner_id', '=', user_partner_id)
            ], limit=1)

            # Guardar intentos
            for answer in selected_answers:
                env_sudo['slide.quiz.attempt'].create({
                    'slide_id': slide_id_int,
                    'partner_id': user_partner_id,
                    'quiz_answer_id': answer.id,
                    'is_correct': answer.is_correct,
                    'attempt_number': current_attempt_number,
                })
            
            # Cálculo de Notas
            slide = env_sudo['slide.slide'].browse(slide_id_int)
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
                
            # Guardado o actualización resiliente a concurrencia de slide.quiz.grade
            try:
                with request.env.cr.savepoint():
                    grade_record = env_sudo['slide.quiz.grade'].search([
                        ('slide_id', '=', slide_id_int),
                        ('partner_id', '=', user_partner_id)
                    ], limit=1)
                    
                    if grade_record:
                        grade_record.write({'attempt_count': current_attempt_number, 'grade': final_grade})
                    else:
                        env_sudo['slide.quiz.grade'].create({
                            'slide_id': slide_id_int,
                            'partner_id': user_partner_id,
                            'attempt_count': current_attempt_number,
                            'grade': final_grade
                        })
            except Exception as e:
                _logger.warning("Concurrencia en guardado de slide.quiz.grade (%s, %s): %s. Reintentando actualización.", slide_id_int, user_partner_id, e)
                try:
                    with request.env.cr.savepoint():
                        grade_record = env_sudo['slide.quiz.grade'].search([
                            ('slide_id', '=', slide_id_int),
                            ('partner_id', '=', user_partner_id)
                        ], limit=1)
                        if grade_record:
                            grade_record.write({'attempt_count': current_attempt_number, 'grade': final_grade})
                except Exception as retry_e:
                    _logger.error("Fallo al reintentar actualización de slide.quiz.grade: %s", retry_e)

            # 4. SOLUCIÓN AL ERROR DE LA PROMESA (JS DUMMY DATA)
            response['rankProgress'] = {
                'previous_rank': {'lower_bound': 0, 'upper_bound': 0, 'motivational': '', 'progress': 0},
                'new_rank': {'karma': 0, 'lower_bound': 0, 'progress': 0},
                'current_rank': {'lower_bound': 0, 'upper_bound': 0, 'motivational': '', 'progress': 0},
                'last_rank': True, 'level_up': False, 'description': ''
            }
            response['quizKarmaWon'] = 0
            response['quizKarmaGain'] = 0

            response['user_grade'] = final_grade

            # 5. CIERRE DEL CICLO (3er Intento)
            if current_attempt_number >= 3:
                if slide_partner:
                    try:
                        with request.env.cr.savepoint():
                            slide_partner.write({'completed': True})
                    except Exception as e:
                        _logger.warning("Error de concurrencia al marcar slide como completado en quiz: %s", e)
                response['completed'] = True

        return response
    
    @http.route([
        '''/slides/slide/<model("slide.slide"):slide>''',
        '''/slides/slide/<model("slide.slide"):slide>/<string:share_token>'''
    ], type='http', auth="public", website=True, sitemap=True)
    def slide_view(self, slide, **kwargs):
        
        # 0. GATEKEEPER DE FICHA DEL ESTUDIANTE:
        # Los estudiantes no pueden comenzar ninguna lección sin haber completado su Ficha de Estudiante.
        user = request.env.user
        if user and not user._is_public() and not user.has_group('base.group_user'):
            partner = user.partner_id
            if hasattr(partner, 'is_student_profile_completed') and not partner.is_student_profile_completed:
                current_path = request.httprequest.full_path
                return request.redirect('/my/student/profile?gate=1&redirect=' + werkzeug.urls.url_quote(current_path))

        # 1. SEGURIDAD: Lógica de secuencia
        if slide.is_locked_by_sequence:
            return request.redirect('/slides/%s' % (slide.channel_id.id))

        # 2. EXPERIENCIA DE USUARIO: Forzar Fullscreen inteligentemente
        current_path = request.httprequest.full_path
        referer = request.httprequest.headers.get('Referer', '') # Averiguamos de dónde viene el usuario
        
        # Si NO tiene el parámetro fullscreen en la URL actual...
        if 'fullscreen=1' not in current_path:
            # Comparamos si viene de estar en fullscreen en esta MISMA lección (le dio al botón Salir)
            if 'fullscreen=1' in referer and str(slide.id) in referer:
                pass # Lo dejamos pasar a la vista normal
            else:
                # Viene de afuera (del menú del curso, un link directo, etc). Lo forzamos.
                separator = '&' if '?' in current_path else '?'
                new_url = f"{current_path}{separator}fullscreen=1"
                return request.redirect(new_url)

        # 3. ÉXITO: Dejamos que Odoo procese la vista
        return super(WebsiteSlidesCustom, self).slide_view(slide, **kwargs)

    # =================================================================
    # NUEVA RUTA: Recuperar las respuestas reales del último intento
    # =================================================================
    @http.route(['/custom_quiz/get_last_answers'], type='json', auth="public", website=True)
    def get_last_answers(self, slide_id):
        if not request.env.user or not request.env.user.partner_id:
            return {'answers': [], 'grade': 0.0, 'is_completed': False, 'attempts_count': 0}
            
        env_sudo = request.env(su=True)
        partner_id = request.env.user.partner_id.id
        slide_id_int = int(slide_id)
        
        # Saber si ya completó el slide
        slide_partner = env_sudo['slide.slide.partner'].search([
            ('slide_id', '=', slide_id_int),
            ('partner_id', '=', partner_id)
        ], limit=1)
        is_completed = slide_partner.completed if slide_partner else False
        
        # Buscar el último intento para saber cuántos lleva
        last_attempt = env_sudo['slide.quiz.attempt'].search([
            ('slide_id', '=', slide_id_int),
            ('partner_id', '=', partner_id)
        ], order='attempt_number desc', limit=1)
        
        # NUEVO: Guardamos el número de intentos consumidos
        attempts_count = last_attempt.attempt_number if last_attempt else 0
        
        if not last_attempt:
            return {'answers': [], 'grade': 0.0, 'is_completed': is_completed, 'attempts_count': attempts_count}
            
        # Traer las respuestas de ese último intento
        attempts = env_sudo['slide.quiz.attempt'].search([
            ('slide_id', '=', slide_id_int),
            ('partner_id', '=', partner_id),
            ('attempt_number', '=', attempts_count)
        ])
        
        # Traer la nota final
        grade_record = env_sudo['slide.quiz.grade'].search([
            ('slide_id', '=', slide_id_int),
            ('partner_id', '=', partner_id)
        ], limit=1)
        
        user_grade = grade_record.grade if grade_record else 0.0
        
        # Devolvemos TODO el paquete completo al Javascript
        return {
            'answers': [{'answer_id': att.quiz_answer_id.id, 'is_correct': att.is_correct} for att in attempts],
            'grade': user_grade,
            'is_completed': is_completed,
            'attempts_count': attempts_count # Le pasamos el contador al JS
        }


    def _get_slide_quiz_data(self, slide):
        # 1. Obtenemos el diccionario original de Odoo
        values = super(WebsiteSlidesCustom, self)._get_slide_quiz_data(slide)

        # 2. Inyectamos la nota y las respuestas reales de nuestro usuario
        if request.env.user and request.env.user.partner_id:
            env_sudo = request.env(su=True)
            partner_id = request.env.user.partner_id.id

            # Buscar su último intento
            last_attempt = env_sudo['slide.quiz.attempt'].search([
                ('slide_id', '=', slide.id),
                ('partner_id', '=', partner_id)
            ], order='attempt_number desc', limit=1)

            if last_attempt:
                attempts = env_sudo['slide.quiz.attempt'].search([
                    ('slide_id', '=', slide.id),
                    ('partner_id', '=', partner_id),
                    ('attempt_number', '=', last_attempt.attempt_number)
                ])
                # Empaquetamos las respuestas reales en una nueva variable del JSON
                values['user_real_answers'] = [{'answer_id': att.quiz_answer_id.id, 'is_correct': att.is_correct} for att in attempts]

            # Buscar su nota final
            grade_record = env_sudo['slide.quiz.grade'].search([
                ('slide_id', '=', slide.id),
                ('partner_id', '=', partner_id)
            ], limit=1)
            
            if grade_record:
                # Metemos la nota en el JSON
                values['user_grade'] = grade_record.grade

        return values

    # =================================================================
    # RUTA: Recibir y guardar el tiempo de video visto
    # =================================================================
    @http.route('/cenipa/track_video_time', type='json', auth='user', website=True)
    def track_video_time(self, slide_id, time_watched, **kwargs):
        user = request.env.user
        if user and not user._is_public() and not user.has_group('base.group_user'):
            if hasattr(user.partner_id, 'is_student_profile_completed') and not user.partner_id.is_student_profile_completed:
                return {'error': 'student_profile_incomplete'}

        if not slide_id or time_watched is None:
            return {'error': 'Datos insuficientes'}

        env_sudo = request.env(su=True)
        slide_id_int = int(slide_id)
        partner_id = request.env.user.partner_id.id
        
        slide = env_sudo['slide.slide'].browse(slide_id_int)
        if not slide.exists():
            return {'error': 'Slide no encontrado'}

        if float(time_watched) > 0:
            # 1. Buscamos desde las 00:00 del día de hoy
            today_start = fields.Datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

            # 2. Verificamos si ya hay un registro hoy para este usuario y slide (protegido con savepoint)
            try:
                with request.env.cr.savepoint():
                    interaction = env_sudo['slide.video.interaction'].search([
                        ('slide_id', '=', slide_id_int),
                        ('partner_id', '=', partner_id),
                        ('date', '>=', today_start)
                    ], limit=1)

                    if interaction:
                        request.env.cr.execute("""
                            UPDATE slide_video_interaction 
                            SET interaction_time = interaction_time + %s,
                                write_date = NOW() AT TIME ZONE 'UTC',
                                write_uid = %s
                            WHERE id = %s
                        """, (float(time_watched), request.env.uid or 1, interaction.id))
                        if hasattr(interaction, 'invalidate_recordset'):
                            interaction.invalidate_recordset(['interaction_time', 'write_date'])
                        elif hasattr(interaction, 'invalidate_cache'):
                            interaction.invalidate_cache(fnames=['interaction_time', 'write_date'], ids=interaction.ids)
                    else:
                        env_sudo['slide.video.interaction'].create({
                            'slide_id': slide_id_int,
                            'partner_id': partner_id,
                            'interaction_time': float(time_watched),
                        })
            except Exception as e:
                _logger.warning("Error de concurrencia al registrar interacción de video: %s", e)

            # 3. Marcar como completado si el tiempo total llega a 15 segs Y NO TIENE QUIZ
            try:
                with request.env.cr.savepoint():
                    slide_partner = env_sudo['slide.slide.partner'].search([
                        ('slide_id', '=', slide_id_int),
                        ('partner_id', '=', partner_id),
                    ], limit=1)

                    if slide_partner and not slide_partner.completed:
                        all_interactions = env_sudo['slide.video.interaction'].search([
                            ('slide_id', '=', slide_id_int),
                            ('partner_id', '=', partner_id),
                        ])
                        total_time = sum(all_interactions.mapped('interaction_time'))
                        if total_time >= 15:
                            # Solo marcamos como completado automáticamente si la lección NO tiene quiz
                            if not slide.question_ids:
                                slide_partner.write({'completed': True})
            except Exception as e:
                _logger.warning("Error de concurrencia al verificar/completar lección de video: %s", e)

        return {'success': True}

    @http.route(['/custom_quiz/accept_grade'], type='json', auth="user", website=True)
    def accept_quiz_grade(self, slide_id):
        env_sudo = request.env(su=True)
        partner_id = request.env.user.partner_id.id
        
        try:
            with request.env.cr.savepoint():
                slide_partner = env_sudo['slide.slide.partner'].search([
                    ('slide_id', '=', int(slide_id)),
                    ('partner_id', '=', partner_id)
                ], limit=1)
                
                if slide_partner:
                    slide_partner.write({'completed': True})
        except Exception as e:
            _logger.warning("Error de concurrencia al marcar lección completada en accept_quiz_grade: %s", e)
            
        return {'success': True}

    @http.route(['/slides/prepare_preview'], type='json', auth='user', methods=['POST'], website=True)
    def prepare_preview(self, channel_id=None, slide_category=None, url=None, **data):
        """Permite reutilizar el mismo link de YouTube / URL externa en múltiples clases de un mismo curso.

        Omite la validación bloqueante nativa por (channel_id, document_id) en Odoo 15.0
        y suprime el aviso de duplicidad 'info' en Odoo 18.0, conservando la validación
        de formato de URL y la extracción de metadatos externos.
        """
        if not url:
            url = data.get('url')
        if not url:
            return {}

        Slide = request.env['slide.slide']
        if hasattr(Slide, '_find_document_data_from_url') and hasattr(Slide, '_parse_document_url'):
            unused, document_id = Slide._find_document_data_from_url(url)
            if not document_id:
                return {'error': _('Please enter valid youtube or google doc url')}
            values = Slide._parse_document_url(url, only_preview_fields=True)
            if values.get('error'):
                return {'error': values['error']}
            return values

        res = super(WebsiteSlidesCustom, self).prepare_preview(channel_id, slide_category, url=url)
        if isinstance(res, dict):
            res.pop('info', None)
        return res

class SlideEnrollController(http.Controller):

    @http.route(['/slides/request_access/<model("slide.channel"):channel>'], type='http', auth="user", website=True)
    def request_course_access(self, channel, **kwargs):
        existing_request = request.env['slide.enroll.request'].sudo().search([
            ('channel_id', '=', channel.id),
            ('user_id', '=', request.env.user.id),
            ('state', '=', 'draft')
        ], limit=1)

        if not existing_request:
            request.env['slide.enroll.request'].sudo().create({
                'channel_id': channel.id,
                'user_id': request.env.user.id,
            })
            
        return request.redirect(channel.website_url)


class SlideProjectController(http.Controller):

    @http.route(['/slides/project/create'], type='http', auth="user", methods=['POST'], website=True)
    def create_project(self, channel_id, name, description, **post):
        participant_ids = request.httprequest.form.getlist('participant_ids')
        
        # Buscar al líder
        leader_partner = request.env['slide.channel.partner'].sudo().search([
            ('channel_id', '=', int(channel_id)),
            ('partner_id', '=', request.env.user.partner_id.id)
        ], limit=1)

        # Empaquetamos al líder y a todos los invitados en una sola lista
        all_participant_ids = [leader_partner.id]
        if participant_ids:
            all_participant_ids.extend([int(p) for p in participant_ids])

        # Creamos el proyecto pasándole la lista completa de una vez
        new_project = request.env['slide.project'].sudo().create({
            'name': name,
            'description': description,
            'channel_id': int(channel_id),
            'leader_id': leader_partner.id,
            'participant_ids': [(6, 0, all_participant_ids)]
        })

        channel = request.env['slide.channel'].sudo().browse(int(channel_id))
        return request.redirect("%s?active_tab=project" % channel.website_url)

    @http.route(['/slides/project/action'], type='http', auth="user", methods=['POST'], website=True)
    def action_project(self, channel_id, action, **post):
        my_partner = request.env['slide.channel.partner'].sudo().search([
            ('channel_id', '=', int(channel_id)),
            ('partner_id', '=', request.env.user.partner_id.id)
        ], limit=1)

        if action == 'accept':
            my_partner.sudo().write({'project_state': 'confirmed'})
        elif action == 'reject':
            project_to_remove = my_partner.project_id.id
            my_partner.sudo().write({
                'project_ids': [(3, project_to_remove)], 
                'project_state': 'pending'
            })

        channel = request.env['slide.channel'].sudo().browse(int(channel_id))
        return request.redirect("%s?active_tab=project" % channel.website_url)

    @http.route(['/slides/project/upload'], type='http', auth="user", methods=['POST'], website=True)
    def upload_deliverable(self, channel_id, project_id, phase_id, file_upload, **post):
        if file_upload:
            file_data = base64.b64encode(file_upload.read())
            
            request.env['slide.project.deliverable'].sudo().create({
                'project_id': int(project_id),
                'phase_id': int(phase_id),
                'author_id': request.env.user.id,
                'file_name': file_upload.filename,
                'file_data': file_data,
                'state': 'delivered'
            })
            
        channel = request.env['slide.channel'].sudo().browse(int(channel_id))
        return request.redirect("%s?active_tab=project" % channel.website_url)

import werkzeug.wrappers
from odoo.addons.web.controllers.main import Database

class DatabaseBlockController(Database):
    @http.route(['/web/database/selector', '/web/database/manager'], type='http', auth='none', csrf=False)
    def selector(self, **kw):
        return werkzeug.wrappers.Response("Forbidden - Database manager is disabled for security (SUSCERTE Compliance)", status=403)

    @http.route('/web/database/list', type='json', auth='none', csrf=False)
    def list(self, **kw):
        return []
