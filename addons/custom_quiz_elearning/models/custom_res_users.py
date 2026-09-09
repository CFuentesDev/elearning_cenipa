from odoo import fields, models, api
from odoo.exceptions import AccessError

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
        if vals.get('is_tutor'):
            # Sincronizar estados asignados al tutor (tutor_state_ids) y custom_state_id
            creator_states = (self.env.user.custom_state_id | self.env.user.secondary_state_ids)
            
            # Si no viene tutor_state_ids pero sí creador con estado, autocompletar con los estados del creador
            if not vals.get('tutor_state_ids') and creator_states:
                vals['tutor_state_ids'] = [(6, 0, creator_states.ids)]
                
            # Mantener custom_state_id alineado con el primer estado de tutor_state_ids o el del creador
            if not vals.get('custom_state_id'):
                if vals.get('tutor_state_ids') and isinstance(vals['tutor_state_ids'], list):
                    for cmd in vals['tutor_state_ids']:
                        if cmd[0] == 6 and cmd[2]:
                            vals['custom_state_id'] = cmd[2][0]
                            break
                if not vals.get('custom_state_id') and self.env.user.custom_state_id:
                    vals['custom_state_id'] = self.env.user.custom_state_id.id

            is_regional = self.env.user.has_group('custom_quiz_elearning.group_gestion_participantes_regional')
            is_admin_part = self.env.user.has_group('custom_quiz_elearning.group_gestion_participantes_admin')
            if (is_regional or is_admin_part) and not self.env.is_admin() and not self.env.user.has_group('base.group_erp_manager'):
                if is_regional and not is_admin_part:
                    allowed_state_ids = creator_states.ids
                    # Validar tanto custom_state_id como tutor_state_ids
                    if vals.get('custom_state_id') and vals['custom_state_id'] not in allowed_state_ids:
                        raise AccessError('No tienes permiso para crear tutores fuera de tu estado asignado.')
                user = super(ResUsers, self.sudo()).create(vals)
                user._limpiar_y_forzar_grupos_tutor()
                return user

        user = super(ResUsers, self).create(vals)
        if user.is_tutor:
            user._limpiar_y_forzar_grupos_tutor()
        return user

    def write(self, vals):
        if self.env.context.get('evitar_bucle_tutor'):
            return super(ResUsers, self).write(vals)

        # Sincronización bidireccional si se actualiza tutor_state_ids o custom_state_id
        if 'tutor_state_ids' in vals and isinstance(vals['tutor_state_ids'], list) and not vals.get('custom_state_id'):
            for cmd in vals['tutor_state_ids']:
                if cmd[0] == 6 and cmd[2]:
                    vals['custom_state_id'] = cmd[2][0]
                    break

        is_regional = self.env.user.has_group('custom_quiz_elearning.group_gestion_participantes_regional')
        is_admin_part = self.env.user.has_group('custom_quiz_elearning.group_gestion_participantes_admin')
        if (is_regional or is_admin_part) and not self.env.is_admin() and not self.env.user.has_group('base.group_erp_manager'):
            if all(u.is_tutor for u in self):
                if is_regional and not is_admin_part:
                    allowed_state_ids = (self.env.user.custom_state_id | self.env.user.secondary_state_ids).ids
                    for u in self:
                        tutor_states = (u.custom_state_id | u.tutor_state_ids).ids
                        if not any(sid in allowed_state_ids for sid in tutor_states):
                            raise AccessError('No tienes permiso para modificar tutores fuera de tu estado asignado.')
                res = super(ResUsers, self.sudo()).write(vals)
                if 'is_tutor' in vals or 'groups_id' in vals:
                    for user in self:
                        if user.is_tutor:
                            user._limpiar_y_forzar_grupos_tutor()
                return res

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
