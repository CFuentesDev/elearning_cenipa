# -*- coding: utf-8 -*-
from odoo import models, fields

class ResPartner(models.Model):
    _inherit = 'res.partner'

    emergency_contact_name = fields.Char(string='Nombre de Contacto de Emergencia')
    emergency_contact_phone = fields.Char(string='Teléfono de Emergencia')
