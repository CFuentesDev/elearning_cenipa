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

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records._sync_projects_exchange_rate()
        return records

    def write(self, vals):
        res = super().write(vals)
        if 'rate' in vals or 'active' in vals or 'date' in vals:
            self._sync_projects_exchange_rate()
        return res

    def _sync_projects_exchange_rate(self):
        latest_rate = self.get_rate_for_date()
        if latest_rate and latest_rate > 1.0:
            projects = self.env['slide.project'].search([
                '|', '|', ('exchange_rate', '<=', 1.0), ('exchange_rate', '=', False), ('exchange_rate', '>', 100000.0)
            ])
            if projects:
                projects.write({'exchange_rate': latest_rate})
