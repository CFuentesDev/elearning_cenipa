from odoo import fields, models, api

class ResUsers(models.Model):
    _inherit = 'res.users'

    is_tutor = fields.Boolean(string='Es Tutor', default=False)

    # 1. Selector de cursos que este tutor va a impartir
    tutor_course_ids = fields.Many2many(
        'slide.channel', 
        'tutor_course_slide_channel_rel', 
        'tutor_id', 
        'channel_id', 
        string='Cursos a tutorar'
    )

    # 2. Participantes asignados (Apunta directamente a las inscripciones del curso)
    slide_participant_ids = fields.Many2many(
        'slide.channel.partner', 
        'tutor_slide_partner_rel', 
        'tutor_id', 
        'slide_partner_id', 
        string='Participantes asignados'
    )

    # participant_user_ids = fields.Many2many(
    #     'res.users', 
    #     'tutor_participant_users_rel', 
    #     'tutor_id', 
    #     'participant_user_id', 
    #     string='Participantes asignados'
    # )

    # available_participant_ids = fields.Many2many(
    #     'res.users', 
    #     compute='_compute_available_participants'
    # )

    # tutor_course_ids = fields.Many2many(
    #     'slide.channel', 
    #     'tutor_course_slide_channel_rel', 
    #     'tutor_id', 
    #     'channel_id', 
    #     string='Cursos a tutorar'
    # )

    # enrolled_course_ids = fields.Many2many(
    #     'slide.channel', 
    #     compute='_compute_enrolled_courses', 
    #     string='Cursos Inscritos'
    # )

    # def _compute_enrolled_courses(self):
    #     """Calcula los cursos en los que está inscrito cada usuario de la lista"""
    #     for user in self:
    #         enrollments = self.env['slide.channel.partner'].search([
    #             ('partner_id', '=', user.partner_id.id)
    #         ])
    #         user.enrolled_course_ids = enrollments.mapped('channel_id')

    # @api.depends_context('uid')
    # def _compute_available_participants(self):
    #     for record in self:
    #         # 1. Buscamos las inscripciones.
    #         enrollments = self.env['slide.channel.partner'].search([])
    #         # 2. Extraemos los usuarios de esas inscripciones.
    #         valid_users = enrollments.mapped('partner_id.user_ids')
    #         # 3. Guardamos los IDs válidos en el campo auxiliar
    #         record.available_participant_ids = valid_users.ids