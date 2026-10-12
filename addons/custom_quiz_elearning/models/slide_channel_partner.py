# -*- coding: utf-8 -*-
from odoo import models, fields, api, exceptions, _


class SlideSlidePartnerCustom(models.Model):
    _inherit = 'slide.slide.partner'

    slide_type = fields.Selection(
        related='slide_id.slide_type',
        string="Tipo",
        readonly=True,
    )
    user_grade = fields.Float(
        string="Calificación",
        compute='_compute_academic_data',
    )
    user_attempts = fields.Integer(
        string="Intentos",
        compute='_compute_academic_data',
    )

    @api.depends('slide_id', 'partner_id')
    def _compute_academic_data(self):
        if not self:
            return

        pairs = [(rec.slide_id.id, rec.partner_id.id) for rec in self if rec.slide_id and rec.partner_id]
        if not pairs:
            for rec in self:
                rec.user_grade = 0.0
                rec.user_attempts = 0
            return

        slide_ids = list({p[0] for p in pairs})
        partner_ids = list({p[1] for p in pairs})

        grades = self.env['slide.quiz.grade'].sudo().search([
            ('slide_id', 'in', slide_ids),
            ('partner_id', 'in', partner_ids),
        ])
        grade_map = {(g.slide_id.id, g.partner_id.id): (g.grade, g.attempt_count) for g in grades}

        for rec in self:
            key = (rec.slide_id.id, rec.partner_id.id)
            if key in grade_map:
                rec.user_grade, rec.user_attempts = grade_map[key]
            else:
                rec.user_grade = 0.0
                rec.user_attempts = 0


class SlideChannelPartnerCustom(models.Model):
    _inherit = 'slide.channel.partner'

    academic_record_ids = fields.Many2many(
        'slide.slide.partner',
        compute='_compute_academic_record_ids',
        string='Registro Académico',
    )
    student_document_ids = fields.One2many(
        related='partner_id.cenipa_student_document_ids',
        string='Recaudos del Estudiante',
        readonly=True
    )

    def action_download_partner_dossier(self):
        """Descarga el expediente ZIP del participante."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/student_documents/download_dossier?partner_ids={self.partner_id.id}&channel_id={self.channel_id.id}',
            'target': 'self',
        }

    def action_download_selected_partners_dossiers(self):
        """Descarga los expedientes ZIP de los participantes seleccionados."""
        if not self:
            raise exceptions.UserError(_("No hay participantes seleccionados para descargar."))
        partner_ids = ','.join(str(p.partner_id.id) for p in self if p.partner_id)
        channel_ids = self.mapped('channel_id')
        channel_param = f'&channel_id={channel_ids[0].id}' if len(channel_ids) == 1 else ''
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/student_documents/download_dossier?partner_ids={partner_ids}{channel_param}',
            'target': 'self',
        }

    def _compute_academic_record_ids(self):
        if not self:
            return

        partner_ids = self.mapped('partner_id').ids
        all_channel_slides = self.mapped('channel_id.slide_ids').filtered(
            lambda s: not s.is_category and s.is_published
        ).ids

        if not partner_ids or not all_channel_slides:
            for rec in self:
                rec.academic_record_ids = self.env['slide.slide.partner']
            return

        # Pre-cargar todos los slide_slide_partner relevantes en una sola consulta
        all_records = self.env['slide.slide.partner'].search([
            ('partner_id', 'in', partner_ids),
            ('slide_id', 'in', all_channel_slides),
        ])
        
        # Mapear por (partner_id, slide_id) para acceso O(1)
        record_by_partner = {}
        for r in all_records:
            record_by_partner.setdefault(r.partner_id.id, []).append(r)

        for rec in self:
            channel_slide_ids = set(rec.channel_id.slide_ids.filtered(
                lambda s: not s.is_category and s.is_published
            ).ids)
            partner_recs = record_by_partner.get(rec.partner_id.id, [])
            matching = [r.id for r in partner_recs if r.slide_id.id in channel_slide_ids]
            rec.academic_record_ids = self.env['slide.slide.partner'].browse(matching)
