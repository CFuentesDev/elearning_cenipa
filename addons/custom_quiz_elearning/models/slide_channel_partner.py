# -*- coding: utf-8 -*-
from odoo import models, fields, api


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
        for rec in self:
            grade_rec = self.env['slide.quiz.grade'].sudo().search([
                ('slide_id', '=', rec.slide_id.id),
                ('partner_id', '=', rec.partner_id.id),
            ], limit=1)
            rec.user_grade = grade_rec.grade if grade_rec else 0.0
            rec.user_attempts = grade_rec.attempt_count if grade_rec else 0


class SlideChannelPartnerCustom(models.Model):
    _inherit = 'slide.channel.partner'

    academic_record_ids = fields.Many2many(
        'slide.slide.partner',
        compute='_compute_academic_record_ids',
        string='Registro Académico',
    )

    def _compute_academic_record_ids(self):
        for rec in self:
            slide_ids = rec.channel_id.slide_ids.filtered(
                lambda s: not s.is_category and s.is_published
            ).ids
            rec.academic_record_ids = self.env['slide.slide.partner'].search([
                ('partner_id', '=', rec.partner_id.id),
                ('slide_id', 'in', slide_ids),
            ])
