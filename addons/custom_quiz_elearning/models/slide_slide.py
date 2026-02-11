# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import AccessError

class Slide(models.Model):
    _inherit = 'slide.slide'

    quiz_attempt_ids = fields.One2many('slide.quiz.attempt', 'slide_id', string="Historial de Intentos")

    is_locked_by_sequence = fields.Boolean(
        string="Bloqueado por Prelación",
        compute='_compute_is_locked_by_sequence'
    )

    @api.depends('channel_id.restrict_sequence', 'channel_id.slide_ids', 'user_membership_id')
    def _compute_is_locked_by_sequence(self):
        # 1. Obtenemos el estado de completado de todos los slides del usuario de una sola vez (Optimización)
        # Esto evita hacer una consulta a la base de datos por cada slide
        user_slides = self.env['slide.slide.partner'].search([
            ('partner_id', '=', self.env.user.partner_id.id),
            ('completed', '=', True)
        ])
        completed_slide_ids = user_slides.mapped('slide_id').ids

        for slide in self:
            slide.is_locked_by_sequence = False
            
            # Si no hay restricción o eres admin/oficial, pase libre
            if not slide.channel_id.restrict_sequence or self.env.user.has_group('website_slides.group_website_slides_officer'):
                continue

            # 2. Buscamos TODOS los slides del curso, ordenados por secuencia y por ID
            # El orden 'sequence asc, id asc' garantiza un orden estricto incluso si tienen la misma secuencia
            course_slides = self.search([
                ('channel_id', '=', slide.channel_id.id),
                ('is_category', '=', False), # Ignoramos secciones
                ('is_published', '=', True)
            ], order='sequence asc, id asc')

            # 3. Convertimos a lista de IDs para trabajar fácil
            slide_ids_list = course_slides.ids

            if slide.id in slide_ids_list:
                my_index = slide_ids_list.index(slide.id)

                # Si NO soy el primero de la lista (índice > 0)
                if my_index > 0:
                    # Obtenemos el ID del slide que está justo antes que yo
                    previous_slide_id = slide_ids_list[my_index - 1]

                    # 4. Verificamos si ese slide previo está en la lista de completados
                    if previous_slide_id not in completed_slide_ids:
                        slide.is_locked_by_sequence = True

    # Opcional: Sobreescribir el chequeo de acceso para ser más estrictos
    def _check_can_access_content(self):
        super(Slide, self)._check_can_access_content()
        if self.is_locked_by_sequence:
             raise AccessError("Debes completar la lección anterior para acceder a este contenido.")


class SlideChannel(models.Model):
    _inherit = 'slide.channel'

    restrict_sequence = fields.Boolean(
            string="Forzar Prelación",
            help="No se podrá acceder al contenido B sin haber finalizado el A."
        )