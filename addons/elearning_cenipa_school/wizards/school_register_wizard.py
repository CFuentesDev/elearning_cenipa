# -*- coding: utf-8 -*-
import re
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class CenipaSchoolRegisterWizard(models.TransientModel):
    _name = 'cenipa.school.register.wizard'
    _description = 'Asistente para Registrar Escuela'

    name = fields.Char(string='Nombre de la Escuela', required=True)
    rif = fields.Char(string='RIF de la Escuela', required=True)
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
    )
    municipality_id = fields.Many2one(
        'res.country.municipality',
        string='Municipio',
        required=True,
        domain="[('state_id', '=', state_id)]",
    )
    parish_id = fields.Many2one(
        'res.country.parish',
        string='Parroquia',
        required=True,
        domain="[('municipality_id', '=', municipality_id)]",
    )
    school_circuit = fields.Char(string='Circuito Escolar', required=True)
    dea_code = fields.Char(
        string='Código DEA (10 caracteres)',
        size=10,
        required=True,
        help='Código DEA de exactamente 10 caracteres de adscripción al MPPE.',
    )
    school_level_type = fields.Selection([
        ('primary', 'Primaria'),
        ('secondary', 'Bachillerato'),
        ('both', 'Ambos'),
    ], string='Tipo de Plantel', required=True, default='primary')
    facilitator_ids = fields.Many2many(
        'res.users',
        string='Facilitadores Asignados',
        domain=lambda self: [('groups_id', 'in', [self.env.ref('elearning_cenipa_school.group_school_facilitator').id])],
    )

    @api.onchange('state_id')
    def _onchange_state_id(self):
        if self.municipality_id and self.municipality_id.state_id != self.state_id:
            self.municipality_id = False
            self.parish_id = False

    @api.onchange('municipality_id')
    def _onchange_municipality_id(self):
        if self.parish_id and self.parish_id.municipality_id != self.municipality_id:
            self.parish_id = False

    def action_register_school(self):
        """Crea el contacto nativo con type='school' y el registro de escuela en el módulo."""
        self.ensure_one()
        dea_clean = (self.dea_code or '').strip().upper()
        rif_clean = (self.rif or '').strip().upper()

        if not re.fullmatch(r'[A-Z0-9]{10}', dea_clean):
            raise ValidationError(_('El Código DEA debe tener exactamente 10 caracteres alfanuméricos.'))
        if not re.fullmatch(r'[VEJPG]-?\d{7,9}-?\d?', rif_clean):
            raise ValidationError(_('Introduzca un RIF válido (ejemplo: J-12345678-9 o J123456789).'))

        partner = self.env['res.partner'].sudo().create({
            'name': self.name.strip(),
            'vat': rif_clean,
            'type': 'school',
            'is_company': True,
            'country_id': self.country_id.id,
            'state_id': self.state_id.id,
        })

        is_manager = self.env.user.has_group('elearning_cenipa_school.group_school_manager')
        facilitators = self.facilitator_ids.ids if is_manager else [self.env.user.id]

        school = self.env['cenipa.school'].create({
            'partner_id': partner.id,
            'name': self.name.strip(),
            'rif': rif_clean,
            'dea_code': dea_clean,
            'school_circuit': self.school_circuit.strip(),
            'school_level_type': self.school_level_type,
            'country_id': self.country_id.id,
            'state_id': self.state_id.id,
            'municipality_id': self.municipality_id.id,
            'parish_id': self.parish_id.id,
            'facilitator_ids': [(6, 0, facilitators)] if facilitators else False,
        })

        return {
            'name': school.name,
            'type': 'ir.actions.act_window',
            'res_model': 'cenipa.school',
            'res_id': school.id,
            'view_mode': 'form',
            'target': 'current',
        }
