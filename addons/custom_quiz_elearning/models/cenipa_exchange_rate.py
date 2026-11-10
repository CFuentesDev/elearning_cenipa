# -*- coding: utf-8 -*-
import json
import logging
import re
import ssl
import urllib.request
from datetime import datetime
from odoo import models, fields, api
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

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
    def fetch_current_bcv_rate(self):
        """
        Consulta servicios externos para obtener la tasa oficial vigente del Banco Central de Venezuela (BCV).
        Utiliza SSL no restrictivo y múltiples fuentes de contingencia (DolarAPI Oficial, DolarAPI Lista y BCV portal).
        Retorna una tupla (rate: float, rate_date: date, source_name: str).
        """
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE

        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'application/json, text/html, */*'
        }

        # 1. Intento: DolarAPI endpoint oficial directo
        try:
            req = urllib.request.Request("https://ve.dolarapi.com/v1/dolares/oficial", headers=headers)
            with urllib.request.urlopen(req, context=ctx, timeout=10) as resp:
                data = json.loads(resp.read().decode('utf-8'))
                promedio = data.get('promedio')
                if promedio and float(promedio) > 0:
                    rate_val = float(promedio)
                    raw_date = data.get('fechaActualizacion') or fields.Date.today()
                    if isinstance(raw_date, str) and 'T' in raw_date:
                        rate_date = fields.Date.to_date(raw_date.split('T')[0])
                    else:
                        rate_date = fields.Date.context_today(self)
                    return rate_val, rate_date, "Dólar API (Oficial BCV)"
        except Exception as e:
            _logger.warning("Fallo al consultar DolarAPI oficial: %s", str(e))

        # 2. Intento: DolarAPI listado general
        try:
            req = urllib.request.Request("https://ve.dolarapi.com/v1/dolares", headers=headers)
            with urllib.request.urlopen(req, context=ctx, timeout=10) as resp:
                items = json.loads(resp.read().decode('utf-8'))
                for item in items:
                    if item.get('fuente') == 'oficial' and item.get('promedio'):
                        rate_val = float(item['promedio'])
                        raw_date = item.get('fechaActualizacion')
                        if isinstance(raw_date, str) and 'T' in raw_date:
                            rate_date = fields.Date.to_date(raw_date.split('T')[0])
                        else:
                            rate_date = fields.Date.context_today(self)
                        return rate_val, rate_date, "Dólar API (Lista Oficial)"
        except Exception as e:
            _logger.warning("Fallo al consultar DolarAPI lista: %s", str(e))

        # 3. Intento: Scrapeo directo portal BCV
        try:
            req = urllib.request.Request("https://www.bcv.org.ve/", headers=headers)
            with urllib.request.urlopen(req, context=ctx, timeout=12) as resp:
                html = resp.read().decode('utf-8', errors='ignore')
                m = re.search(r'id=[\"\']dolar[\"\'].*?<strong>\s*([\d,\.]+)\s*</strong>', html, re.S | re.I)
                if m:
                    clean_str = m.group(1).replace('.', '').replace(',', '.')
                    rate_val = float(clean_str)
                    return rate_val, fields.Date.context_today(self), "Portal Oficial BCV"
        except Exception as e:
            _logger.warning("Fallo al consultar portal web BCV: %s", str(e))

        return None, None, None

    def action_fetch_bcv_rate(self):
        """
        Acción invocable desde botón en formulario/lista o desde tarea programada (cron).
        Obtiene la tasa oficial e inserta o actualiza el registro correspondiente.
        """
        rate_val, rate_date, source_label = self.fetch_current_bcv_rate()
        if not rate_val or rate_val <= 1.0:
            raise UserError("No se pudo obtener la tasa oficial del BCV desde los servicios en línea. Por favor verifique la conexión a Internet o ingrese la tasa manualmente.")

        target_date = rate_date or fields.Date.context_today(self)
        date_str = target_date.strftime('%d/%m/%Y') if hasattr(target_date, 'strftime') else str(target_date)
        ref_name = f"Tasa Oficial BCV ({date_str})"

        # Si se invoca sobre un registro específico (ej. botón en formulario existente)
        if len(self) == 1 and self.id:
            self.write({
                'name': ref_name,
                'date': target_date,
                'rate': rate_val,
                'source': 'bcv_api',
                'active': True
            })
            record = self
        else:
            # Buscar si ya existe un registro para esa fecha exacta
            existing = self.search([('date', '=', target_date)], limit=1)
            if existing:
                existing.write({
                    'name': ref_name,
                    'rate': rate_val,
                    'source': 'bcv_api',
                    'active': True
                })
                record = existing
            else:
                record = self.create({
                    'name': ref_name,
                    'date': target_date,
                    'rate': rate_val,
                    'source': 'bcv_api',
                    'active': True
                })

        record._sync_projects_exchange_rate()

        msg = f"Tasa Oficial BCV sincronizada con éxito: {rate_val:.4f} Bs./USD (Fecha: {date_str}) desde {source_label}."
        _logger.info(msg)

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Sincronización Exitosa',
                'message': msg,
                'type': 'success',
                'sticky': False,
                'next': {'type': 'ir.actions.act_window_close'} if len(self) > 1 else None
            }
        }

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
