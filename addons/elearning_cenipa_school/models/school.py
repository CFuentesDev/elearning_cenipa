# -*- coding: utf-8 -*-
import re
from odoo import models, fields, api, _
from odoo.exceptions import AccessError, ValidationError


class CenipaSchool(models.Model):
    _name = 'cenipa.school'
    _description = 'Escuela CENIPA'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name asc, id desc'

    _sql_constraints = [
        ('dea_code_unique', 'unique(dea_code)', 'Ya existe una escuela registrada con este Código DEA.'),
        ('rif_unique', 'unique(rif)', 'Ya existe una escuela registrada con este RIF.'),
        ('partner_unique', 'unique(partner_id)', 'Este contacto ya se encuentra asociado a otra escuela.'),
    ]

    partner_id = fields.Many2one(
        'res.partner',
        string='Contacto Nativo',
        required=True,
        ondelete='restrict',
        tracking=True,
    )
    name = fields.Char(string='Nombre de la Escuela', required=True, tracking=True)
    rif = fields.Char(string='RIF de la Escuela', required=True, tracking=True)
    dea_code = fields.Char(
        string='Código DEA (Adscripción MPPE)',
        size=10,
        required=True,
        tracking=True,
        help='Código DEA de exactamente 10 caracteres alfanuméricos de adscripción al MPPE.',
    )
    school_circuit = fields.Char(string='Circuito Escolar', required=True, tracking=True)
    school_level_type = fields.Selection([
        ('primary', 'Primaria'),
        ('secondary', 'Bachillerato'),
        ('both', 'Ambos'),
    ], string='Tipo de Plantel', required=True, default='primary', tracking=True)

    country_id = fields.Many2one(
        'res.country',
        string='País',
        default=lambda self: self.env.ref('base.ve', raise_if_not_found=False),
        required=True,
    )
    state_id = fields.Many2one(
        'res.country.state',
        string='Estado',
        required=True,
        domain="[('country_id', '=?', country_id)]",
        tracking=True,
    )
    municipality_id = fields.Many2one(
        'res.country.municipality',
        string='Municipio',
        required=True,
        domain="[('state_id', '=', state_id)]",
        tracking=True,
    )
    parish_id = fields.Many2one(
        'res.country.parish',
        string='Parroquia',
        required=True,
        domain="[('municipality_id', '=', municipality_id)]",
        tracking=True,
    )

    facilitator_ids = fields.Many2many(
        'res.users',
        'cenipa_school_facilitator_rel',
        'school_id',
        'user_id',
        string='Facilitadores / Docentes Asignados',
        domain=lambda self: [('groups_id', 'in', [self.env.ref('elearning_cenipa_school.group_school_facilitator').id])],
        tracking=True,
    )
    is_unassigned = fields.Boolean(
        string='Sin Facilitador Asignado',
        compute='_compute_is_unassigned',
        store=True,
        index=True,
    )
    can_self_assign = fields.Boolean(
        string='Puede Autoasignarse',
        compute='_compute_can_self_assign',
    )
    is_school_manager = fields.Boolean(
        string='Es Administrador Escolar',
        compute='_compute_is_school_manager',
    )

    grade_ids = fields.One2many(
        'cenipa.school.grade',
        'school_id',
        string='Grados y Secciones',
    )
    grade_count = fields.Integer(
        string='Cantidad de Grados',
        compute='_compute_school_indicators',
        store=True,
    )
    pending_visit_count = fields.Integer(
        string='Visitas Pendientes',
        compute='_compute_school_indicators',
        store=True,
    )
    has_pending_visits = fields.Boolean(
        string='Tiene Visitas Pendientes',
        compute='_compute_school_indicators',
        store=True,
    )
    total_students = fields.Integer(
        string='Total Alumnos',
        compute='_compute_school_indicators',
        store=True,
    )
    active = fields.Boolean(default=True, string='Activo')

    @api.depends('facilitator_ids')
    def _compute_is_unassigned(self):
        for school in self:
            school.is_unassigned = not bool(school.facilitator_ids)

    def _compute_is_school_manager(self):
        is_mgr = self.env.user.has_group('elearning_cenipa_school.group_school_manager')
        for school in self:
            school.is_school_manager = is_mgr

    @api.depends('is_unassigned', 'state_id', 'facilitator_ids')
    def _compute_can_self_assign(self):
        user = self.env.user
        allowed_states = (user.custom_state_id | user.secondary_state_ids).ids
        is_facilitator = user.has_group('elearning_cenipa_school.group_school_facilitator')
        for school in self:
            school.can_self_assign = bool(
                is_facilitator
                and school.is_unassigned
                and school.state_id
                and school.state_id.id in allowed_states
                and user not in school.facilitator_ids
            )

    @api.depends('grade_ids', 'grade_ids.has_pending_visits', 'grade_ids.pending_visits_count', 'grade_ids.students_count')
    def _compute_school_indicators(self):
        for school in self:
            grades = school.grade_ids
            school.grade_count = len(grades)
            school.pending_visit_count = sum(grades.mapped('pending_visits_count'))
            school.has_pending_visits = any(grades.mapped('has_pending_visits'))
            school.total_students = sum(grades.mapped('students_count'))

    @api.onchange('state_id')
    def _onchange_state_id(self):
        if self.municipality_id and self.municipality_id.state_id != self.state_id:
            self.municipality_id = False
            self.parish_id = False

    @api.onchange('municipality_id')
    def _onchange_municipality_id(self):
        if self.parish_id and self.parish_id.municipality_id != self.municipality_id:
            self.parish_id = False

    @api.constrains('dea_code')
    def _check_dea_code(self):
        for school in self:
            code = (school.dea_code or '').strip().upper()
            if not re.fullmatch(r'[A-Z0-9]{10}', code):
                raise ValidationError(_('El Código DEA debe tener exactamente 10 caracteres alfanuméricos.'))

    @api.constrains('rif')
    def _check_rif(self):
        for school in self:
            rif_clean = (school.rif or '').strip().upper()
            if not re.fullmatch(r'[VEJPG]-?\d{7,9}-?\d?', rif_clean):
                raise ValidationError(_('Introduzca un RIF válido (ejemplo: J-12345678-9 o J123456789).'))

    @api.constrains('state_id', 'municipality_id', 'parish_id')
    def _check_geography_hierarchy(self):
        for school in self:
            if school.municipality_id and school.municipality_id.state_id != school.state_id:
                raise ValidationError(_('El municipio seleccionado no pertenece al estado de la escuela.'))
            if school.parish_id and school.parish_id.municipality_id != school.municipality_id:
                raise ValidationError(_('La parroquia seleccionada no pertenece al municipio de la escuela.'))

    @api.model_create_multi
    def create(self, vals_list):
        Partner = self.env['res.partner'].sudo()
        for vals in vals_list:
            if vals.get('dea_code'):
                vals['dea_code'] = vals['dea_code'].strip().upper()
            if vals.get('rif'):
                vals['rif'] = vals['rif'].strip().upper()
            if not vals.get('partner_id'):
                partner = Partner.create({
                    'name': vals.get('name'),
                    'vat': vals.get('rif'),
                    'type': 'school',
                    'is_company': True,
                    'country_id': vals.get('country_id') or (self.env.ref('base.ve', raise_if_not_found=False).id if self.env.ref('base.ve', raise_if_not_found=False) else False),
                    'state_id': vals.get('state_id'),
                })
                vals['partner_id'] = partner.id
        return super(CenipaSchool, self).create(vals_list)

    def write(self, vals):
        if 'facilitator_ids' in vals and not self.env.su and not self.env.user.has_group('elearning_cenipa_school.group_school_manager'):
            raise AccessError(_('Solo el Usuario Administrador puede asignar o modificar facilitadores de una escuela.'))
        if vals.get('dea_code'):
            vals['dea_code'] = vals['dea_code'].strip().upper()
        if vals.get('rif'):
            vals['rif'] = vals['rif'].strip().upper()

        res = super(CenipaSchool, self).write(vals)

        partner_sync_fields = {'name', 'rif', 'country_id', 'state_id'}
        if partner_sync_fields.intersection(vals.keys()):
            for school in self:
                partner_vals = {}
                if 'name' in vals:
                    partner_vals['name'] = school.name
                if 'rif' in vals:
                    partner_vals['vat'] = school.rif
                if 'country_id' in vals:
                    partner_vals['country_id'] = school.country_id.id
                if 'state_id' in vals:
                    partner_vals['state_id'] = school.state_id.id
                if partner_vals and school.partner_id:
                    school.partner_id.sudo().write(partner_vals)
        return res

    def action_self_assign(self):
        """Permite al facilitador autoasignarse una escuela sin facilitador de su estado."""
        self.ensure_one()
        user = self.env.user
        if not user.has_group('elearning_cenipa_school.group_school_facilitator'):
            raise AccessError(_('Solo los usuarios Facilitadores/Docentes pueden autoasignarse escuelas.'))
        if not self.is_unassigned:
            raise ValidationError(_('Esta escuela ya cuenta con un facilitador asignado.'))
        allowed_states = (user.custom_state_id | user.secondary_state_ids).ids
        if self.state_id.id not in allowed_states and not user.has_group('elearning_cenipa_school.group_school_manager'):
            raise AccessError(_('Solo puede autoasignarse escuelas sin asignar ubicadas en su estado.'))

        self.sudo().write({'facilitator_ids': [(4, user.id)]})
        self.message_post(body=_('El facilitador %s se autoasignó a esta escuela.') % user.name)
        return True

    def action_view_grades(self):
        self.ensure_one()
        return {
            'name': _('Grados de %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'cenipa.school.grade',
            'view_mode': 'tree,form',
            'domain': [('school_id', '=', self.id)],
            'context': {'default_school_id': self.id},
        }

    def action_view_students(self):
        self.ensure_one()
        return {
            'name': _('Alumnos de %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'cenipa.school.student',
            'view_mode': 'tree',
            'domain': [('grade_id.school_id', '=', self.id)],
        }

    def action_view_pending_visits(self):
        self.ensure_one()
        return {
            'name': _('Visitas Pendientes de %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'cenipa.school.visit',
            'view_mode': 'tree,form',
            'domain': [('school_id', '=', self.id), ('state', '=', 'pending')],
        }
