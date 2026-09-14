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
            # 0. Adopción automática: Si el usuario ya existe por login, email o cédula (vat)
            login = (vals.get('login') or '').strip()
            email = (vals.get('email') or '').strip()
            vat = (vals.get('vat') or '').strip()

            domain_or = []
            if login:
                domain_or.append(('login', '=ilike', login))
                domain_or.append(('email', '=ilike', login))
            if email and email.lower() != login.lower():
                domain_or.append(('email', '=ilike', email))
                domain_or.append(('login', '=ilike', email))
            if vat:
                import re
                clean_vat = re.sub(r'[\s\.\-]', '', vat)
                if clean_vat:
                    domain_or.append(('vat', '=', clean_vat))

            existing_user = False
            if domain_or:
                search_domain = ['|'] * (len(domain_or) - 1) + domain_or
                existing_user = self.sudo().search(search_domain, limit=1)

            if existing_user:
                # El usuario ya existe en el sistema.
                # Lo marcamos automáticamente como tutor y le asignamos nuestro estado.
                creator_states = (self.env.user.custom_state_id | self.env.user.secondary_state_ids | self.env.user.tutor_state_ids)
                canon_creator_state_ids = [self._canonicalize_state_id(s.id) for s in creator_states if s.id]

                # Estados provenientes del formulario
                form_state_ids = []
                if vals.get('tutor_state_ids') and isinstance(vals['tutor_state_ids'], list):
                    for cmd in vals['tutor_state_ids']:
                        if cmd[0] == 6 and cmd[2]:
                            form_state_ids.extend([self._canonicalize_state_id(sid) for sid in cmd[2]])
                        elif cmd[0] == 4:
                            form_state_ids.append(self._canonicalize_state_id(cmd[1]))
                if vals.get('custom_state_id'):
                    form_state_ids.append(self._canonicalize_state_id(vals['custom_state_id']))

                # Combinar estados existentes con los del creador y formulario
                all_target_states = set(existing_user.tutor_state_ids.ids) | set(canon_creator_state_ids) | set(form_state_ids)
                ve_states = self.env['res.country.state'].sudo().search([
                    ('id', 'in', list(all_target_states)),
                    ('country_id.code', '=', 'VE')
                ])
                final_state_ids = ve_states.ids

                update_vals = {
                    'is_tutor': True,
                    'tutor_state_ids': [(6, 0, final_state_ids)],
                }

                # Cursos si vinieron en el formulario
                form_course_ids = []
                if vals.get('tutor_course_ids') and isinstance(vals['tutor_course_ids'], list):
                    for cmd in vals['tutor_course_ids']:
                        if cmd[0] == 6 and cmd[2]:
                            form_course_ids.extend(cmd[2])
                        elif cmd[0] == 4:
                            form_course_ids.append(cmd[1])
                if form_course_ids:
                    merged_courses = set(existing_user.tutor_course_ids.ids) | set(form_course_ids)
                    update_vals['tutor_course_ids'] = [(6, 0, list(merged_courses))]

                # Si no tiene estado principal, asignar el primero
                if not existing_user.custom_state_id and final_state_ids:
                    update_vals['custom_state_id'] = final_state_ids[0]

                # Completar campos de contacto si están vacíos
                if vals.get('name') and (not existing_user.name or existing_user.name == existing_user.login):
                    update_vals['name'] = vals['name']
                if vals.get('phone') and not existing_user.phone:
                    update_vals['phone'] = vals['phone']
                if vals.get('vat') and not existing_user.vat:
                    update_vals['vat'] = vals['vat']

                existing_user.sudo().write(update_vals)
                existing_user._limpiar_y_forzar_grupos_tutor()
                return existing_user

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
            portal_group = self.env.ref('base.group_portal', raise_if_not_found=False)
            
            if tutor_group and base_user_group:
                current_groups = set(user.sudo().groups_id.ids)
                if portal_group and portal_group.id in current_groups:
                    current_groups.remove(portal_group.id)
                current_groups.add(base_user_group.id)
                current_groups.add(tutor_group.id)
                user.with_context(evitar_bucle_tutor=True).sudo().groups_id = [(6, 0, list(current_groups))]
