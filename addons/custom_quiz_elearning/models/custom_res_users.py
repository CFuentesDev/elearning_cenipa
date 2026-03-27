from odoo import fields, models, api

class ResUsers(models.Model):
    _inherit = 'res.users'

    is_tutor = fields.Boolean(string='Es Tutor', default=False)

    participant_user_ids = fields.Many2many(
        'res.users', 
        'tutor_participant_users_rel', 
        'tutor_id', 
        'participant_user_id', 
        string='Participantes asignados'
    )

    # Campo auxiliar oculto para calcular quiénes son realmente estudiantes
    available_participant_ids = fields.Many2many(
        'res.users', 
        compute='_compute_available_participants'
    )

    @api.depends_context('uid')
    def _compute_available_participants(self):
        for record in self:
            # 1. Buscamos las inscripciones. 
            # ¡MAGIA!: Gracias a tu security.xml, Odoo filtrará esto automáticamente.
            # El Admin obtendrá TODAS las inscripciones.
            # El Regional obtendrá SOLO las inscripciones de su estado.
            enrollments = self.env['slide.channel.partner'].search([])
            
            # 2. Extraemos los usuarios de esas inscripciones.
            # Al usar .mapped(), Odoo automáticamente elimina los duplicados.
            # Si Misael está en 5 cursos, aquí solo saldrá 1 vez.
            valid_users = enrollments.mapped('partner_id.user_ids')
            
            # 3. Guardamos los IDs válidos en el campo auxiliar
            record.available_participant_ids = valid_users.ids