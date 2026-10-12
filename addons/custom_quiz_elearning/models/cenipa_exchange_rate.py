# -*- coding: utf-8 -*-
from odoo import models, fields, api

class CenipaExchangeRate(models.Model):
    _name = 'cenipa.exchange.rate'
    _description = 'Tasa de Cambio Oficial (BCV)'
    _order = 'date desc, id desc'

    name = fields.Char(
        string='Descripción / Referencia', 
        default='Tasa Oficial BCV', 
        required=True
    )
    date = fields.Date(
        string='Fecha', 
        default=fields.Date.context_today, 
        required=True, 
        index=True
    )
    rate = fields.Float(
        string='Tasa (Bs. / USD)', 
        digits=(12, 4), 
        required=True, 
        default=1.0,
        help="Cantidad de Bolívares (VES) equivalentes a 1 Dólar estadounidense (USD)."
    )
    source = fields.Selection([
        ('manual', 'Carga Manual'),
        ('bcv_api', 'Sincronización Automática (API BCV / Dólar API)'),
        ('other', 'Otro')
    ], string='Origen de la Tasa', default='manual', required=True)
    active = fields.Boolean(string='Activo', default=True)

    @api.model
    def get_rate_for_date(self, target_date=None):
        """
        Obtiene la tasa de cambio vigente más reciente para la fecha especificada (o hoy).
        Si no hay tasa para esa fecha exacta, busca la tasa anterior más próxima.
        """
        if not target_date:
            target_date = fields.Date.context_today(self)
        rec = self.search([
            ('date', '<=', target_date),
            ('active', '=', True)
        ], order='date desc, id desc', limit=1)
        if not rec:
            rec = self.search([('active', '=', True)], order='date desc, id desc', limit=1)
        return rec.rate if rec and rec.rate > 0 else 1.0
