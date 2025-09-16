# -*- coding: utf-8 -*-

from odoo import http
from odoo.addons.auth_signup.controllers.main import AuthSignupHome
from odoo.http import request
class MyController(http.Controller):
    @http.route('/inicio', auth='public', website=True)
    def elearning_courses(self, **kw):
        # Buscar los cursos publicados
        published_courses = http.request.env['slide.channel'].sudo().search([('is_published', '=', True)])

        # Buscar todas las categorías disponibles
        course_categories = http.request.env['slide.channel.tag'].sudo().search([])

        # Pasar ambos conjuntos de datos a la plantilla
        return http.request.render('web_drivers.elearning_template', {
            'courses': published_courses,
            'categories': course_categories,
        })


class AuthSignupHomeVat(AuthSignupHome):

    def _prepare_signup_values(self, qcontext):
        values = super(AuthSignupHomeVat, self)._prepare_signup_values(qcontext)
        if 'vat' in qcontext:
            values['vat'] = qcontext.get('vat')
        return values


    @http.route('/web/signup', type='http', auth='public', website=True, sitemap=False)
    def web_auth_signup(self, *args, **kw):
        qcontext = self.get_auth_signup_qcontext()
        res = super(AuthSignupHomeVat, self).web_auth_signup()
        user = request.env['res.users'].sudo().search([("login", "=", qcontext.get("login"))])
        user.sudo().write({'vat': kw.get('vat') })
        return res