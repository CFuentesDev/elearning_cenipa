import logging
from odoo import models, api

_logger = logging.getLogger(__name__)

class SlideChannel(models.Model):
    _inherit = 'slide.channel'

    def _check_and_generate_auto_certification(self, slide, partner):
        print(f"AutoCertification: Checking requirements for partner {partner.name} (ID: {partner.id}) on slide {slide.id}", flush=True)
        """Lógica interna de validación y marcado"""
        # 1. Obtener slides requeridos (sin categorías ni la certificación misma)
        required_slides = self.slide_ids.filtered(
            lambda s: s.is_published and not s.is_category and s.slide_type != 'certification'
        )
        
        # 2. Contar completados en Odoo 15
        completed_count = self.env['slide.slide.partner'].sudo().search_count([
            ('partner_id', '=', partner.id),
            ('slide_id', 'in', required_slides.ids),
            ('completed', '=', True)
        ])
        print(f"AutoCertification: Required: {len(required_slides)} | Completed: {completed_count}", flush=True)

        # 3. Si terminó todo lo demás, forzamos el éxito
        if len(required_slides) > 0 and completed_count >= len(required_slides):
            print(f"AutoCertification: Requirements met. Generating certification for {partner.name}", flush=True)
            # Crear respuesta de encuesta si no existe
            existing = self.env['survey.user_input'].sudo().search([
                ('survey_id', '=', slide.survey_id.id),
                ('partner_id', '=', partner.id),
                ('scoring_success', '=', True)
            ], limit=1)

            if not existing:
                self.env['survey.user_input'].sudo().create({
                    'survey_id': slide.survey_id.id,
                    'partner_id': partner.id,
                    'scoring_success': True,
                    'state': 'done',
                    'scoring_percentage': 100.0,
                    'slide_id': slide.id,
                })

            # MARCAR EL CHECK VERDE (Actualiza el círculo de tu imagen)
            lp = self.env['slide.slide.partner'].sudo().search([
                ('slide_id', '=', slide.id),
                ('partner_id', '=', partner.id)
            ], limit=1)
            
            if lp:
                if not lp.completed:
                    lp.sudo().write({'completed': True})
            else:
                self.env['slide.slide.partner'].sudo().create({
                    'slide_id': slide.id,
                    'partner_id': partner.id,
                    'completed': True
                })