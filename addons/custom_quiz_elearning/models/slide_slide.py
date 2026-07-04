# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import AccessError

class SlideChannel(models.Model):
    _inherit = 'slide.channel'

    restrict_sequence = fields.Boolean(
            string="Forzar Prelación",
            help="No se podrá acceder al contenido B sin haber finalizado el A."
        )

    project_phase_ids = fields.Many2many(
        'slide.project.phase',
        string="Fases del Proyecto Dummy"
    )

    custom_has_pending_request = fields.Boolean(
        string="Tiene solicitud pendiente",
        compute="_compute_custom_has_pending_request"
    )



    project_template_id = fields.Many2one(
        'slide.project.form.template',
        string='Plantilla de Formulario Dinámico',
        help='Plantilla de campos dinámicos que se usará cuando los participantes creen un proyecto en este curso.'
    )

    def _compute_custom_has_pending_request(self):
        for channel in self:
            if self.env.user == self.env.ref('base.public_user'):
                channel.custom_has_pending_request = False
            else:
                request = self.env['slide.enroll.request'].search([
                    ('channel_id', '=', channel.id),
                    ('user_id', '=', self.env.user.id),
                    ('state', 'in', ['draft', 'approved']) 
                ], limit=1)
                
                channel.custom_has_pending_request = bool(request)

    def _get_default_enroll_msg(self):
        return _('Solicitar Acceso')

    def action_fix_slide_sections(self):
        for channel in self:
            slides = channel.slide_ids.sorted(key=lambda s: (s.sequence, s.is_category, s.id))
            seq = 10
            for slide in slides:
                slide.sequence = seq
                seq += 10
        self.mapped('slide_ids')._compute_category_id()

class SlideProjectPhase(models.Model):
    _name = 'slide.project.phase'
    _description = 'Fase del Proyecto'
    _order = 'sequence, id'

    sequence = fields.Integer(string='Secuencia', default=10)
    name = fields.Char(string='Nombre de la Fase', required=True)
    instruction = fields.Text(string='Instrucciones')
    instruction_file_ids = fields.Many2many(
        'ir.attachment', 
        string='Archivos de Instrucciones'
    )
    template_id = fields.Many2one('slide.project.form.template', string='Plantilla', ondelete='cascade')

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for record in records:
            if record.instruction_file_ids:
                record.instruction_file_ids.sudo().write({
                    'res_model': self._name,
                    'res_id': record.id,
                    'public': True
                })
        return records

    def write(self, vals):
        res = super().write(vals)
        if 'instruction_file_ids' in vals:
            for record in self:
                record.instruction_file_ids.sudo().write({
                    'res_model': self._name,
                    'res_id': record.id,
                    'public': True
                })
        return res


class Slide(models.Model):
    _inherit = 'slide.slide'

    @api.depends('channel_id.slide_ids.is_category', 'channel_id.slide_ids.sequence')
    def _compute_category_id(self):
        """Match section assignment to the backend content list order.

        Odoo's default tie-breaker for equal sequences differs from the
        content tab list (_order), which can leave published slides linked
        to the wrong section and show sections as (vacío) on the website.
        """
        self.category_id = False

        channel_slides = {}
        for slide in self:
            if slide.channel_id.id not in channel_slides:
                channel_slides[slide.channel_id.id] = slide.channel_id.slide_ids

        for slides in channel_slides.values():
            current_category = self.env['slide.slide']
            slide_list = sorted(slides, key=lambda s: (s.sequence, s.is_category, s.id))
            for slide in slide_list:
                if slide.is_category:
                    current_category = slide
                elif slide.category_id != current_category:
                    slide.category_id = current_category.id if current_category else False

    quiz_attempt_ids = fields.One2many('slide.quiz.attempt', 'slide_id', string="Historial de Intentos")

    is_locked_by_sequence = fields.Boolean(
        string="Bloqueado por Prelación",
        compute='_compute_is_locked_by_sequence'
    )

    @api.depends('channel_id.restrict_sequence', 'channel_id.slide_ids', 'user_membership_id')
    def _compute_is_locked_by_sequence(self):
        # 1. Obtenemos el estado de completado de todos los slides del usuario de una sola vez
        user_slides = self.env['slide.slide.partner'].sudo().search([
            ('partner_id', '=', self.env.user.partner_id.id),
            ('completed', '=', True)
        ])
        completed_slide_ids = user_slides.mapped('slide_id').ids

        for slide in self:
            slide.is_locked_by_sequence = False

            if not slide.channel_id.restrict_sequence or self.env.user.has_group('website_slides.group_website_slides_officer'):
                continue

            # 2. Buscamos TODOS los slides del curso, ordenados por secuencia
            course_slides = self.search([
                ('channel_id', '=', slide.channel_id.id),
                ('is_category', '=', False), # Ignoramos secciones
                ('is_published', '=', True)
            ], order='sequence asc, id asc')

            # 3. Convertimos a lista de IDs para trabajar fácil
            slide_ids_list = course_slides.ids

            if slide.id in slide_ids_list:
                my_index = slide_ids_list.index(slide.id)

                if my_index > 0:
                    previous_slide_id = slide_ids_list[my_index - 1]

                    # 4. Verificamos si ese slide previo está en la lista de completados
                    if previous_slide_id not in completed_slide_ids:
                        slide.is_locked_by_sequence = True

    def _check_can_access_content(self):
        super(Slide, self)._check_can_access_content()
        if self.is_locked_by_sequence:
             raise AccessError("Debes completar la lección anterior para acceder a este contenido.")

    user_attempts_count = fields.Integer(
        string="Intentos del Usuario",
        compute='_compute_user_attempts_count'
    )


    def _compute_user_attempts_count(self):
        for slide in self:
            attempts = self.env['slide.quiz.attempt'].sudo().search([
                ('slide_id', '=', slide.id),
                ('partner_id', '=', self.env.user.partner_id.id)
            ])

            if attempts:
                slide.user_attempts_count = max(attempts.mapped('attempt_number'))
            else:
                slide.user_attempts_count = 0

    user_grade = fields.Float(compute='_compute_user_grade')

    def _compute_user_grade(self):
        for slide in self:
            grade_rec = self.env['slide.quiz.grade'].sudo().search([
                ('slide_id', '=', slide.id),
                ('partner_id', '=', self.env.user.partner_id.id)
            ], limit=1)

            slide.user_grade = grade_rec.grade if grade_rec else 0.0

    video_interaction_ids = fields.One2many(
        'slide.video.interaction', 
        'slide_id', 
        string="Tiempos de Interacción"
    )


class SlideVideoInteraction(models.Model):
    _name = 'slide.video.interaction'
    _description = 'Registro de Tiempo de Visualización de Video'
    _order = 'date desc'

    slide_id = fields.Many2one('slide.slide', string="Contenido", ondelete='cascade')
    partner_id = fields.Many2one('res.partner', string="Participante")
    interaction_time = fields.Float(string="Segundos acumulados")
    display_time = fields.Char(string="Tiempo de Interacción", compute='_compute_display_time')
    
    date = fields.Datetime(string="Fecha", default=fields.Datetime.now)

    @api.depends('interaction_time')
    def _compute_display_time(self):
        for rec in self:
            if rec.interaction_time:
                # Convertimos los segundos a formato legible
                total_seconds = int(rec.interaction_time)
                hours = total_seconds // 3600
                minutes = (total_seconds % 3600) // 60
                seconds = total_seconds % 60
                rec.display_time = f"{hours:02d}:{minutes:02d}:{seconds:02d}"
            else:
                rec.display_time = "00:00:00"