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
        if 'custom_sex' in qcontext:
            values['custom_sex'] = qcontext.get('custom_sex')
        if 'custom_dob' in qcontext:
            values['custom_dob'] = qcontext.get('custom_dob')
        if 'custom_country_id' in qcontext:
            values['custom_country_id'] = qcontext.get('custom_country_id')
        if 'custom_state_id' in qcontext:
            values['custom_state_id'] = qcontext.get('custom_state_id')
        if 'custom_municipality_id' in qcontext:
            values['custom_municipality_id'] = qcontext.get('custom_municipality_id')
        if 'custom_parish_id' in qcontext:
            values['custom_parish_id'] = qcontext.get('custom_parish_id')
        if 'edu_sel' in qcontext:
            values['edu_sel'] = qcontext.get('edu_sel')
        if 'work_state' in qcontext:
            values['work_state'] = qcontext.get('work_state')
        if 'ocupation_sel' in qcontext:
            values['ocupation_sel'] = qcontext.get('ocupation_sel')
        if 'entity_sel' in qcontext:
            values['entity_sel'] = qcontext.get('entity_sel')
        if 'referal_sel' in qcontext:
            values['referal_sel'] = qcontext.get('referal_sel')
        return values


    @http.route('/web/signup', type='http', auth='public', website=True, sitemap=False)
    def web_auth_signup(self, *args, **kw):
        qcontext = self.get_auth_signup_qcontext()
        res = super(AuthSignupHomeVat, self).web_auth_signup()
        user = request.env['res.users'].sudo().search([("login", "=", qcontext.get("login"))])
        user.sudo().write({'vat': kw.get('vat'),
                           'custom_sex': kw.get('custom_sex'),
                           'custom_dob': kw.get('custom_dob'),
                           'custom_country_id': kw.get('custom_country_id'),
                           'custom_state_id': kw.get('custom_state_id'),
                           'custom_municipality_id': kw.get('custom_municipality_id'),
                           'custom_parish_id': kw.get('custom_parish_id'),
                           'edu_sel': kw.get('edu_sel'),
                           'work_state': kw.get('work_state'),
                           'ocupation_sel': kw.get('ocupation_sel'),
                           'entity_sel': kw.get('entity_sel'),
                           'referal_sel': kw.get('referal_sel')})
        return res