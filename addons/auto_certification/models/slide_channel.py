from odoo import models, api

class SlideChannel(models.Model):
    _inherit = 'slide.channel'

    def _get_statistics(self):
        """
        Este método se llama siempre que se carga la vista del curso para calcular 
        el progreso. Aprovechamos este 'hook' para verificar la auto-certificación.
        """
        res = super(SlideChannel, self)._get_statistics()
        
        for channel in self:
            # Solo si el usuario actual es miembro
            if channel.is_member:
                partner = self.env.user.partner_id
                # Buscamos si existe un slide de certificación automática
                auto_slide = channel.slide_ids.filtered(
                    lambda s: s.slide_type == 'certification' and 
                              getattr(s, 'is_auto_pass_certification', False)
                )
                
                if auto_slide:
                    # Validamos si el resto de lecciones están completas
                    channel._check_and_generate_auto_certification(auto_slide[:1], partner)
        
        return res

    def _check_and_generate_auto_certification(self, slide, partner):
        """Lógica interna de validación y marcado"""
        # 1. Obtener slides requeridos (sin categorías ni la certificación misma)
        required_slides = self.slide_ids.filtered(
            lambda s: s.is_published and s.slide_type not in ('category', 'certification')
        )
        
        # 2. Contar completados en Odoo 15
        completed_count = self.env['slide.slide.partner'].sudo().search_count([
            ('partner_id', '=', partner.id),
            ('slide_id', 'in', required_slides.ids),
            ('completed', '=', True)
        ])

        # 3. Si terminó todo lo demás, forzamos el éxito
        if len(required_slides) > 0 and completed_count >= len(required_slides):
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