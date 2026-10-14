# -*- coding: utf-8 -*-
from odoo import models, fields, api
import logging

_logger = logging.getLogger(__name__)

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


class SlideQuizGrade(models.Model):
    _name = 'slide.quiz.grade'
    _description = 'Calificaciones Finales de Quiz'
    _order = 'create_date desc'

    _sql_constraints = [
        ('unique_grade_per_student', 'unique(slide_id, partner_id)', 
         'Solo debe existir una nota final por Quiz y Estudiante.')
    ]

    create_date = fields.Datetime(string="Fecha", default=fields.Datetime.now, readonly=True)
    slide_id = fields.Many2one('slide.slide', string="Contenido", required=True, ondelete='cascade')
    channel_id = fields.Many2one('slide.channel', related='slide_id.channel_id', string="Curso", store=True)
    partner_id = fields.Many2one('res.partner', string="Participante", required=True, ondelete='cascade')
    attempt_count = fields.Integer(string="Intentos", default=1)
    grade = fields.Float(string="Calificación", default=0.0)

    @api.model
    def action_migrate_historical_grades_batch(self):
        # Agrupar todos los intentos en milisegundos
        grouped_attempts = self.env['slide.quiz.attempt'].sudo().read_group(
            domain=[], 
            fields=['slide_id', 'partner_id', 'attempt_number:max'],
            groupby=['slide_id', 'partner_id'],
            lazy=False
        )

        # OPTIMIZACIÓN EXTREMA: Consultar SQL directo para saber quién ya tiene nota
        self.env.cr.execute("SELECT slide_id, partner_id FROM slide_quiz_grade")
        graded_keys = set(self.env.cr.fetchall()) # Retorna un set de tuplas (slide_id, partner_id)

        # Separar a los que aún les falta calificación
        pending_groups = []
        for group in grouped_attempts:
            s_id = group.get('slide_id')[0] if isinstance(group.get('slide_id'), tuple) else group.get('slide_id')
            p_id = group.get('partner_id')[0] if isinstance(group.get('partner_id'), tuple) else group.get('partner_id')
            
            if s_id and p_id and (s_id, p_id) not in graded_keys:
                pending_groups.append({
                    'slide_id': s_id,
                    'partner_id': p_id,
                    'max_attempt': group.get('attempt_number')
                })

        total_pendientes = len(pending_groups)

        if total_pendientes == 0:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': '¡Migración Finalizada!',
                    'message': 'Todos los participantes históricos ya tienen su calificación calculada.',
                    'type': 'success',
                    'sticky': False,
                }
            }

        lote = pending_groups[:1000]
        registros_creados = 0

        for item in lote:
            s_id = item['slide_id']
            p_id = item['partner_id']
            max_attempt = item['max_attempt']

            last_attempts = self.env['slide.quiz.attempt'].sudo().search([
                ('slide_id', '=', s_id),
                ('partner_id', '=', p_id),
                ('attempt_number', '=', max_attempt)
            ])

            correct_answers_count = len(last_attempts.filtered(lambda a: a.is_correct))
            slide = self.env['slide.slide'].sudo().browse(s_id)
            total_questions = len(slide.question_ids)

            if total_questions > 0:
                if max_attempt == 1:
                    base_score = 20.0
                elif max_attempt == 2:
                    base_score = 17.0
                else:
                    base_score = 15.0 
                
                final_grade = base_score * (correct_answers_count / total_questions)

                try:
                    with self.env.cr.savepoint():
                        self.sudo().create({
                            'slide_id': s_id,
                            'partner_id': p_id,
                            'attempt_count': max_attempt,
                            'grade': final_grade
                        })
                        registros_creados += 1
                except Exception:
                    pass

        # Devolvemos la notificación de progreso a la Interfaz de Odoo
        faltan = total_pendientes - registros_creados

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Procesando Migración...',
                'message': f'Se calcularon {registros_creados} calificaciones nuevas. Faltan {faltan} participantes por procesar. Vuelve a hacer clic en el botón.',
                'type': 'warning',
                'sticky': True,
            }
        }

    # =================================================================================
    # FUNCIÓN: MARCAR QUIZZES COMO COMPLETADOS
    # =================================================================================
    @api.model
    def action_mark_completed_batch(self):
        grouped_attempts = self.env['slide.quiz.attempt'].sudo().read_group(
            domain=[], 
            fields=['slide_id', 'partner_id', 'attempt_number:max'],
            groupby=['slide_id', 'partner_id'],
            lazy=False
        )

        self.env.cr.execute("SELECT slide_id, partner_id FROM slide_slide_partner WHERE completed = true")
        completed_keys = set(self.env.cr.fetchall())

        #Separar pendientes que tengan >= 1 intentos
        pending_groups = []
        for group in grouped_attempts:
            max_attempt = group.get('attempt_number')
            
            # Filtramos solo a los que ya llegaron a su límite de intentos (1 o más)
            if max_attempt and max_attempt >= 1:
                s_id = group.get('slide_id')[0] if isinstance(group.get('slide_id'), tuple) else group.get('slide_id')
                p_id = group.get('partner_id')[0] if isinstance(group.get('partner_id'), tuple) else group.get('partner_id')
                
                # Verificamos que no esté en la lista de los que ya tienen completed = True
                if s_id and p_id and (s_id, p_id) not in completed_keys:
                    pending_groups.append({
                        'slide_id': s_id,
                        'partner_id': p_id
                    })

        total_pendientes = len(pending_groups)

        if total_pendientes == 0:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': '¡Actualización Finalizada!',
                    'message': 'Todos los participantes con 3 o más intentos ya fueron marcados como completados.',
                    'type': 'success',
                    'sticky': False,
                }
            }

        lote = pending_groups[:1000]
        registros_actualizados = 0

        for item in lote:
            s_id = item['slide_id']
            p_id = item['partner_id']

            # Buscar el registro nativo de seguimiento de Odoo
            slide_partner = self.env['slide.slide.partner'].sudo().search([
                ('slide_id', '=', s_id),
                ('partner_id', '=', p_id)
            ], limit=1)

            if slide_partner:
                try:
                    slide_partner.sudo().write({'completed': True})
                    registros_actualizados += 1
                except Exception:
                    pass

        faltan = total_pendientes - registros_actualizados

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Actualizando Progreso...',
                'message': f'Se actualizaron {registros_actualizados} registros a Completado. Faltan {faltan}. Vuelve a hacer clic en el botón.',
                'type': 'warning',
                'sticky': True,
            }
        }