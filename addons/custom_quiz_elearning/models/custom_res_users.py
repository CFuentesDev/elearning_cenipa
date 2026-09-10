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
        string='Estados Asignados (Tutor)',
        domain="[('country_id.code', '=', 'VE')]"
    )

    @api.model
    def _canonicalize_state_id(self, state_id):
        """Mapea IDs de estados duplicados (ej. 3143, 3145 para Nueva Esparta)
        al registro institucional canónico de CENIPA (ej. 1613 EDO. NVA.ESPARTA)."""
        if not state_id:
            return state_id
        state = self.env['res.country.state'].sudo().browse(state_id)
        if not state.exists():
            return state_id
        if state.code and state.code.startswith('code'):
            return state.id
        
        # Mapeo por palabra clave del nombre
        raw_name = (state.name or '').upper().replace('ESTADO', '').replace('EDO.', '').replace('EDO', '').strip()
        domain = [
            ('country_id', '=', state.country_id.id),
            ('code', '=like', 'code%'),
        ]
        match = self.env['res.country.state'].sudo().search(domain + [('name', 'ilike', raw_name)], limit=1)
        if not match and len(raw_name) >= 5:
            match = self.env['res.country.state'].sudo().search(domain + [('name', 'ilike', raw_name[-5:])], limit=1)
        return match.id if match else state.id

    @api.model
    def _get_allowed_and_equivalent_state_ids(self, user):
        """Devuelve el conjunto de IDs canónicos asignados al usuario creador
        más cualquier ID duplicado equivalente existente en la BD."""
        user_states = user.custom_state_id | user.secondary_state_ids | user.tutor_state_ids
        if not user_states:
            return []
        
        canonical_ids = set()
        for s in user_states:
            canonical_ids.add(self._canonicalize_state_id(s.id))
            
        all_allowed_ids = set(canonical_ids)
        for c_id in canonical_ids:
            c_state = self.env['res.country.state'].sudo().browse(c_id)
            if c_state.exists():
                raw_name = (c_state.name or '').upper().replace('ESTADO', '').replace('EDO.', '').replace('EDO', '').strip()
                domain = [
                    ('country_id', '=', c_state.country_id.id),
                    '|', ('name', 'ilike', raw_name), ('name', 'ilike', '%' + raw_name[-5:] + '%')
                ]
                duplicates = self.env['res.country.state'].sudo().search(domain)
                all_allowed_ids.update(duplicates.ids)
                
        return list(all_allowed_ids)

    @api.model
    def create(self, vals):
        if vals.get('is_tutor'):
            # 1. Canonicalizar custom_state_id si viene en vals
            if vals.get('custom_state_id'):
                vals['custom_state_id'] = self._canonicalize_state_id(vals['custom_state_id'])

            # 2. Canonicalizar tutor_state_ids si viene en vals
            if vals.get('tutor_state_ids') and isinstance(vals['tutor_state_ids'], list):
                new_cmds = []
                for cmd in vals['tutor_state_ids']:
                    if cmd[0] == 6 and cmd[2]:
                        canon_ids = list(dict.fromkeys(self._canonicalize_state_id(sid) for sid in cmd[2]))
                        new_cmds.append((6, 0, canon_ids))
                    else:
                        new_cmds.append(cmd)
                vals['tutor_state_ids'] = new_cmds

            # 3. Autocompletar tutor_state_ids si no fue especificado
            creator_states = (self.env.user.custom_state_id | self.env.user.secondary_state_ids | self.env.user.tutor_state_ids)
            if not vals.get('tutor_state_ids'):
                if vals.get('custom_state_id'):
                    vals['tutor_state_ids'] = [(6, 0, [vals['custom_state_id']])]
                elif creator_states:
                    canon_creator_ids = list(dict.fromkeys(self._canonicalize_state_id(s.id) for s in creator_states))
                    vals['tutor_state_ids'] = [(6, 0, canon_creator_ids)]

            # 4. Mantener custom_state_id alineado con el primer estado de tutor_state_ids
            if not vals.get('custom_state_id'):
                if vals.get('tutor_state_ids') and isinstance(vals['tutor_state_ids'], list):
                    for cmd in vals['tutor_state_ids']:
                        if cmd[0] == 6 and cmd[2]:
                            vals['custom_state_id'] = cmd[2][0]
                            break
                if not vals.get('custom_state_id') and self.env.user.custom_state_id:
                    vals['custom_state_id'] = self._canonicalize_state_id(self.env.user.custom_state_id.id)

            # 5. Validación de permisos territoriales para Coordinador Regional
            is_regional = self.env.user.has_group('custom_quiz_elearning.group_gestion_participantes_regional')
            is_admin_part = self.env.user.has_group('custom_quiz_elearning.group_gestion_participantes_admin')
            if (is_regional or is_admin_part) and not self.env.is_admin() and not self.env.user.has_group('base.group_erp_manager'):
                if is_regional and not is_admin_part:
                    allowed_state_ids = self._get_allowed_and_equivalent_state_ids(self.env.user)
                    # Validar residencia personal
                    if vals.get('custom_state_id') and vals['custom_state_id'] not in allowed_state_ids:
                        raise AccessError('No tienes permiso para crear tutores fuera de tu estado asignado.')
                    # Validar estados de tutoría
                    if vals.get('tutor_state_ids') and isinstance(vals['tutor_state_ids'], list):
                        for cmd in vals['tutor_state_ids']:
                            if cmd[0] == 6 and cmd[2]:
                                if any(sid not in allowed_state_ids for sid in cmd[2]):
                                    raise AccessError('No tienes permiso para asignar estados de tutoría fuera de tu estado asignado.')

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

        # 1. Canonicalizar custom_state_id si viene en vals
        if vals.get('custom_state_id'):
            vals['custom_state_id'] = self._canonicalize_state_id(vals['custom_state_id'])

        # 2. Canonicalizar tutor_state_ids si viene en vals
        if vals.get('tutor_state_ids') and isinstance(vals['tutor_state_ids'], list):
            new_cmds = []
            for cmd in vals['tutor_state_ids']:
                if cmd[0] == 6 and cmd[2]:
                    canon_ids = list(dict.fromkeys(self._canonicalize_state_id(sid) for sid in cmd[2]))
                    new_cmds.append((6, 0, canon_ids))
                else:
                    new_cmds.append(cmd)
            vals['tutor_state_ids'] = new_cmds

        # Sincronización bidireccional si se actualiza tutor_state_ids y no custom_state_id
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
                    allowed_state_ids = self._get_allowed_and_equivalent_state_ids(self.env.user)
                    for u in self:
                        tutor_states = (u.custom_state_id | u.tutor_state_ids).ids
                        canon_tutor_states = [self._canonicalize_state_id(sid) for sid in tutor_states]
                        if not any(sid in allowed_state_ids for sid in canon_tutor_states):
                            raise AccessError('No tienes permiso para modificar tutores fuera de tu estado asignado.')
                    if vals.get('custom_state_id') and vals['custom_state_id'] not in allowed_state_ids:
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
