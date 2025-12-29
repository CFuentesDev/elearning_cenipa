# -*- coding: utf-8 -*-

import logging
from odoo import models, fields, api

_logger = logging.getLogger(__name__)
# Mensaje de control para verificar en consola que el archivo se ha cargado
print("AutoCertification: slides_slide.py loaded successfully", flush=True)

class Slide(models.Model):
    _inherit = 'slide.slide'

    is_auto_certification = fields.Boolean(compute='_compute_is_auto_certification')

    is_auto_pass_certification = fields.Boolean(
        string="Certificación Automática",
        compute='_compute_is_auto_pass_certification',
        store=True  # Recomendado para que el XML lo lea rápido
    )

    @api.depends('survey_id.scoring_type')
    def _compute_is_auto_certification(self):
        for slide in self:
            slide.is_auto_certification = slide.survey_id.scoring_type == 'auto_pass'
    def _compute_is_auto_pass_certification(self):
        for slide in self:
            # Sudo es vital aquí para evitar errores de AccessError en el sitio web
            slide.is_auto_pass_certification = (
                slide.slide_type == 'certification' and 
                slide.survey_id.sudo().scoring_type == 'auto_pass'
            )

    def _attempt_auto_certification(self, partner):
        """ Lógica centralizada para verificar y generar certificación """
        print(f"AutoCertification: Checking requirements for partner {partner.name} on slide {self.id}", flush=True)
        
        # Usamos sudo para lecturas de configuración del curso
        channel_sudo = self.channel_id.sudo()
        certification_slides = channel_sudo.slide_ids.filtered(
            lambda s: s.slide_type == 'certification' and s.survey_id.scoring_type == 'auto_pass'
        )
        
        if not certification_slides:
            return

        for certification_slide in certification_slides:
            # Verificar si ya está completada
            if self.env['slide.slide.partner'].sudo().search_count([
                ('slide_id', '=', certification_slide.id),
                ('partner_id', '=', partner.id),
                ('completed', '=', True)
            ]):
                print(f"AutoCertification: Certification {certification_slide.id} already done", flush=True)
                continue

            # Slides requeridas (publicadas, no secciones, no la certificación misma)
            required_slides = channel_sudo.slide_ids.filtered(
                lambda s: s.is_published and not s.is_category and s.id != certification_slide.id
            )

            # Slides completadas por el usuario
            completed_slide_partners = self.env['slide.slide.partner'].sudo().search([
                ('channel_id', '=', self.channel_id.id),
                ('partner_id', '=', partner.id),
                ('completed', '=', True)
            ])
            completed_slide_ids = set(completed_slide_partners.mapped('slide_id').ids)
            
            # Aseguramos que la slide actual se considere completada
            completed_slide_ids.add(self.id)

            print(f"AutoCertification: Required: {len(required_slides)} | Completed: {len(completed_slide_ids)}", flush=True)

            if set(required_slides.ids).issubset(completed_slide_ids):
                print(f"AutoCertification: Generating certification {certification_slide.id}", flush=True)
                self._generate_auto_certification(certification_slide, partner)
            else:
                print("AutoCertification: Requirements NOT met yet.", flush=True)

    def _generate_auto_certification(self, certification_slide, partner=None):
        partner = partner or self.env.user.partner_id
        survey = certification_slide.survey_id
        
        # Generar un token único es importante para que el link de descarga funcione
        import uuid

        user_input = self.env['survey.user_input'].sudo().create({
            'survey_id': survey.id,
            'partner_id': partner.id,
            'email': partner.email,
            'state': 'done',
            'scoring_success': True,
            'scoring_percentage': 100.0,
            'access_token': str(uuid.uuid4()), # Token necesario para la descarga
            'deadline': fields.Datetime.now(),
        })
        _logger.info("AutoCertification: Created survey.user_input %s", user_input.id)

        # Forzamos los valores con write para evitar que los métodos compute los sobrescriban a False/0
        user_input.write({
            'scoring_success': True,
            'scoring_percentage': 99.0
        })

        # Obtener o crear la relación slide-partner
        slide_partner = self.env['slide.slide.partner'].sudo().search([
            ('slide_id', '=', certification_slide.id),
            ('partner_id', '=', partner.id)
        ], limit=1)

        if not slide_partner:
            slide_partner = self.env['slide.slide.partner'].sudo().create({
                'slide_id': certification_slide.id,
                'channel_id': certification_slide.channel_id.id,
                'partner_id': partner.id,
            })

        # Vincular el intento a la slide y marcar como completado
        # Esto habilita el botón de descarga en la vista del curso
        user_input.write({'slide_partner_id': slide_partner.id})
        slide_partner.write({'completed': True, 'survey_scoring_success': True})
        _logger.info("AutoCertification: Marked slide_partner %s as completed", slide_partner.id)


class SlidePartner(models.Model):
    _inherit = 'slide.slide.partner'

    def write(self, vals):
        res = super(SlidePartner, self).write(vals)
        if vals.get('completed'):
            for record in self:
                print(f"AutoCertification: SlidePartner write detected completion for slide {record.slide_id.id}", flush=True)
                # CAMBIO: Llamamos directamente a la función del canal para unificar la lógica y los logs
                channel = record.channel_id
                auto_slides = channel.slide_ids.filtered(
                    lambda s: s.slide_type == 'certification' and getattr(s, 'is_auto_pass_certification', False)
                )
                for slide in auto_slides:
                    channel._check_and_generate_auto_certification(slide, record.partner_id)
        return res

    @api.model
    def create(self, vals):
        record = super(SlidePartner, self).create(vals)
        if vals.get('completed'):
            print(f"AutoCertification: SlidePartner create detected completion for slide {record.slide_id.id}", flush=True)
            # CAMBIO: Llamamos directamente a la función del canal
            channel = record.channel_id
            auto_slides = channel.slide_ids.filtered(
                lambda s: s.slide_type == 'certification' and getattr(s, 'is_auto_pass_certification', False)
            )
            for slide in auto_slides:
                channel._check_and_generate_auto_certification(slide, record.partner_id)
        return record