# -*- coding: utf-8 -*-
from odoo import models, fields, api


class ResPartner(models.Model):
    _inherit = 'res.partner'

    type = fields.Selection(
        selection_add=[('school', 'Escuela')],
        ondelete={'school': 'set default'},
    )
    school_ids = fields.One2many(
        'cenipa.school',
        'partner_id',
        string='Fichas Escolares',
    )
    is_school = fields.Boolean(
        string='Es Escuela',
        compute='_compute_is_school',
        store=True,
    )

    @api.depends('type')
    def _compute_is_school(self):
        for partner in self:
            partner.is_school = (partner.type == 'school')
