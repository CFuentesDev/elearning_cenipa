from odoo import http
from odoo.http import request
from odoo.addons.website_slides.controllers.main import WebsiteSlides

class WebsiteSlidesCustom(WebsiteSlides):

    @http.route()
    def channel(self, channel, category=None, tag=None, search=None, **kw):
        """
        Esta ruta es la que carga la página principal del curso.
        Al intervenir aquí, garantizamos que cuando el HTML llegue al navegador,
        los círculos ya tengan la información de 'completado'.
        """
        if request.env.user and channel.is_member:
            partner = request.env.user.partner_id
            
            # 1. Buscamos el contenido de certificación automática
            auto_slide = channel.slide_ids.filtered(
                lambda s: s.slide_type == 'certification' and getattr(s, 'is_auto_pass_certification', False)
            )

            if auto_slide:
                # 2. Verificamos si los demás contenidos están listos
                required_slides = channel.slide_ids.filtered(
                    lambda s: s.is_published and s.slide_type not in ('category', 'certification')
                )
                
                # Usamos sudo para evitar problemas de permisos en la lectura de progreso
                completed_count = request.env['slide.slide.partner'].sudo().search_count([
                    ('partner_id', '=', partner.id),
                    ('slide_id', 'in', required_slides.ids),
                    ('completed', '=', True)
                ])

                # 3. Si terminó todo, marcamos la certificación antes de cargar la página
                if required_slides and completed_count >= len(required_slides):
                    self._ensure_certification_state(auto_slide[:1], partner)

        # 4. Retornamos la respuesta original: ahora llevará los datos actualizados
        return super(WebsiteSlidesCustom, self).channel(channel, category=category, tag=tag, search=search, **kw)

    def _ensure_certification_state(self, slide, partner):
        """Garantiza que existan los registros de éxito en la DB"""
        # Crear entrada en encuesta si falta
        exists = request.env['survey.user_input'].sudo().search_count([
            ('survey_id', '=', slide.survey_id.id),
            ('partner_id', '=', partner.id),
            ('scoring_success', '=', True)
        ])
        if not exists:
            request.env['survey.user_input'].sudo().create({
                'survey_id': slide.survey_id.id,
                'partner_id': partner.id,
                'scoring_success': True,
                'state': 'done',
                'scoring_percentage': 100.0,
                'slide_id': slide.id,
            })

        # Marcar el progreso del slide
        lp = request.env['slide.slide.partner'].sudo().search([
            ('slide_id', '=', slide.id),
            ('partner_id', '=', partner.id)
        ], limit=1)
        
        if lp:
            if not lp.completed:
                lp.sudo().write({'completed': True})
        else:
            request.env['slide.slide.partner'].sudo().create({
                'slide_id': slide.id,
                'partner_id': partner.id,
                'completed': True
            })