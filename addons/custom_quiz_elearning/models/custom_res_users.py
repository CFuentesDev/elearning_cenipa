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

    # 2. Participantes asignados
    slide_participant_ids = fields.Many2many(
        'slide.channel.partner', 
        'tutor_slide_partner_rel', 
        'tutor_id', 
        'slide_partner_id', 
        string='Participantes asignados'
    )

    # 3. Estados asignados al tutor
    tutor_state_ids = fields.Many2many(
        'res.country.state',
        'tutor_res_country_state_rel',
        'tutor_id',
        'state_id',
        string='Estados Asignados (Tutor)'
    )

    @api.model
    def create(self, vals):
        user = super(ResUsers, self).create(vals)
        if user.is_tutor:
            user._limpiar_y_forzar_grupos_tutor()
        return user

    def write(self, vals):
        if self.env.context.get('evitar_bucle_tutor'):
            return super(ResUsers, self).write(vals)

        res = super(ResUsers, self).write(vals)
        
        if 'is_tutor' in vals or 'groups_id' in vals:
            for user in self:
                if user.is_tutor:
                    user._limpiar_y_forzar_grupos_tutor()
                elif 'is_tutor' in vals and not user.is_tutor:
                    tutor_group = self.env.ref('custom_quiz_elearning.group_gestion_participantes_tutor', raise_if_not_found=False)
                    if tutor_group:
                        user.with_context(evitar_bucle_tutor=True).sudo().groups_id = [(3, tutor_group.id)]
        return res

    def _limpiar_y_forzar_grupos_tutor(self):
        for user in self:
            tutor_group = self.env.ref('custom_quiz_elearning.group_gestion_participantes_tutor', raise_if_not_found=False)
            base_user_group = self.env.ref('base.group_user', raise_if_not_found=False)
            
            if tutor_group and base_user_group:
                user.with_context(evitar_bucle_tutor=True).sudo().groups_id = [(6, 0, [base_user_group.id, tutor_group.id])]