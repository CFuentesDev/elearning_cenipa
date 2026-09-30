# -*- coding: utf-8 -*-

from odoo import http
from odoo.addons.auth_signup.controllers.main import AuthSignupHome
from odoo.addons.portal.controllers.portal import CustomerPortal
from odoo.http import request
from odoo.exceptions import ValidationError

import re
from ..validation import validate_model_values

from datetime import date
import re
from ..validation import validate_model_values

from datetime import datetime

class MyController(http.Controller):
    @http.route("/inicio", auth="public", website=True)
    def elearning_courses(self, **kw):
        # Buscar los cursos publicados
        published_courses = (
            http.request.env["slide.channel"]
            .sudo()
            .search(
                [
                    ("is_published", "=", True),
                    "|",
                    ("website_id", "=", False),
                    ("website_id", "=", http.request.website.id),
                ]
            )
        )

        # Buscar todas las categorías disponibles
        course_categories = http.request.env["slide.channel.tag"].sudo().search([])

        # Pasar ambos conjuntos de datos a la plantilla
        return http.request.render(
            "web_drivers.elearning_template",
            {
                "courses": published_courses,
                "categories": course_categories,
            },
        )


class AuthSignupHomeVat(AuthSignupHome):
    @http.route()
    def web_login(self, redirect=None, **kw):
        if request.httprequest.method == 'POST':
            login = kw.get('login', '')
            password = kw.get('password', '')
            if not isinstance(login, str) or not 1 <= len(login) <= 254 or not isinstance(password, str) or not 1 <= len(password) <= 1024:
                values = self.get_auth_signup_qcontext()
                values['error'] = 'Introduzca un usuario y una contraseña válidos.'
                return request.render('web.login', values)
        return super().web_login(redirect=redirect, **kw)

    @http.route()
    def web_auth_reset_password(self, *args, **kw):
        if request.httprequest.method == 'POST':
            values = self.get_auth_signup_qcontext()
            try:
                validate_model_values(request.env, 'res.users', {k: v for k, v in kw.items() if k in ('login', 'password', 'confirm_password')})
            except ValueError as error:
                values['error'] = str(error)
                return request.render('auth_signup.reset_password', values)
        return super().web_auth_reset_password(*args, **kw)

    def _prepare_signup_values(self, qcontext):
        values = super(AuthSignupHomeVat, self)._prepare_signup_values(qcontext)

        if qcontext.get("doc_type"):
            values["doc_type"] = qcontext.get("doc_type")
        if qcontext.get("vat"):
            values["vat"] = re.sub(r'[\s\.]', '', str(qcontext.get("vat")))
        if qcontext.get("phone"):
            values["phone"] = re.sub(r'[\s\.]', '', str(qcontext.get("phone")))

        if qcontext.get("custom_sex"):
            values["custom_sex"] = qcontext.get("custom_sex")
        if qcontext.get("custom_dob"):
            values["custom_dob"] = qcontext.get("custom_dob")
        if qcontext.get("custom_country_id"):
            values["custom_country_id"] = qcontext.get("custom_country_id")
        if qcontext.get("custom_state_id"):
            values["custom_state_id"] = qcontext.get("custom_state_id")
        if qcontext.get("custom_municipality_id"):
            values["custom_municipality_id"] = qcontext.get("custom_municipality_id")
        if qcontext.get("custom_parish_id"):
            values["custom_parish_id"] = qcontext.get("custom_parish_id")
        if qcontext.get("edu_sel"):
            values["edu_sel"] = qcontext.get("edu_sel")
        if qcontext.get("work_state"):
            values["work_state"] = qcontext.get("work_state")
        if qcontext.get("ocupation_sel"):
            values["ocupation_sel"] = qcontext.get("ocupation_sel")
        if qcontext.get("entity_sel"):
            values["entity_sel"] = qcontext.get("entity_sel")
        if qcontext.get("referal_sel"):
            values["referal_sel"] = qcontext.get("referal_sel")
        return values

    @http.route("/web/signup", type="http", auth="public", website=True, sitemap=False)
    def web_auth_signup(self, *args, **kw):
        qcontext = self.get_auth_signup_qcontext()
        
        # 1. Validar duplicados de Cédula y Teléfono MANUALMENTE antes de molestar a la base de datos
        if request.httprequest.method == "POST":
            try:
                validate_model_values(request.env, 'res.users', {
                    key: value for key, value in kw.items()
                    if key in request.env['res.users']._fields or key in ('password', 'confirm_password')
                })
            except ValueError as error:
                qcontext['error'] = str(error)
            vat_clean = re.sub(r'[\s\.]', '', kw.get("vat") or '')
            phone_clean = re.sub(r'[\s\.]', '', kw.get("phone") or '')
            
            User = request.env["res.users"].sudo()
            
            if vat_clean and User.search_count([("vat", "=", vat_clean)]) > 0:
                qcontext["error"] = "Ya existe un usuario registrado con esta Cédula."
            elif phone_clean and User.search_count([("phone", "=", phone_clean)]) > 0:
                qcontext["error"] = "Ya existe un usuario registrado con este Teléfono."

        # 2. Dejar que Odoo procese el registro. (Si no hay error, esto llama internamente al modelo que configuramos arriba)
        if "error" not in qcontext:
            res = super(AuthSignupHomeVat, self).web_auth_signup()
        else:
            res = request.render("auth_signup.signup", qcontext)

        # 3. Cargar opciones de los selects SIEMPRE que se muestre el formulario (en GET o en error de POST)
        if hasattr(res, "qcontext"):
            res.qcontext.update({
                "custom_country_id": [(c.id, c.name) for c in request.env["res.country"].sudo().search([])],
                "custom_state_id": [(s.id, s.name, s.country_id.id) for s in request.env["res.country.state"].sudo().search([])],
                "custom_municipality_id": [(m.id, m.name, m.state_id.id) for m in request.env["res.country.municipality"].sudo().search([])],
                "custom_parish_id": [(p.id, p.name, p.municipality_id.id) for p in request.env["res.country.parish"].sudo().search([])],
                "custom_ethnic_group_id": [(e.id, e.name) for e in request.env["res.ethnic.group"].sudo().search([('active', '=', True)])],
                "edu_sel": [
                    ("no_education", "Sin escolaridad"), 
                    ("pre_school", "Educación Pre Escolar"), 
                    ("primary_education", "Educación Básica (Primaria)"), 
                    ("general_secondary", "Educación Media General (1ero a 3er año de Bachillerato)"), 
                    ("diversified_secondary", "Educación Diversificada (4to a 6to año)"), 
                    ("undergraduate", "Educación Universitaria Pregrado (TSU, Licenciado o Ingeniero)"), 
                    ("postgraduate", "Educación Universitaria Postgrado (Especialización Técnica, Especialización, Maestría o Doctorado)")
                ],
                "work_state": [
                    ("public_employee", "Empleado Institución Pública"), 
                    ("private_employee", "Empleado Institución Privada"), 
                    ("self_employed", "Trabajo Independiente"), 
                    ("unemployed", "Desempleado")
                ],
                "ocupation_sel": [
                    ("student", "Estudiante"), 
                    ("teacher", "Docente"), 
                    ("scientific_researcher", "Investigador Científico"), 
                    ("fisherman", "Pescador"), 
                    ("aquaculturist", "Acuicultor"), 
                    ("public_servant", "Servidor Público"), 
                    ("freelance_professional", "Profesional Libre Ejercicio"), 
                    ("other", "Otro")
                ],
                "entity_sel": [
                    ("mpppa", "MPPPA"), 
                    ("insopesca", "INSOPESCA"), 
                    ("corpesca", "CORPESCA"), 
                    ("fonpesca", "FONPESCA"), 
                    ("cenipa", "CENIPA"), 
                    ("pescalba", "PESCALBA"), 
                    ("juventud_pesquera", "Juventud Pesquera"), 
                    ("conppa", "CONPPA"), 
                    ("cooperativa", "Cooperativa"), 
                    ("movimiento_estudiantil", "Movimiento Estudiantil"), 
                    ("consejo_comunal", "Consejo Comunal")
                ],
                "referal_sel": [
                    ("social_network", "Redes Sociales del MPPPA y entes adscritos"), 
                    ("telecom", "Medios de comunicación (radio, prensa, web)"), 
                    ("chat_apps", "Canales informativos de Whatsapp, Telegram, otros")
                ],
                "custom_sex": [
                    ("male", "Masculino"), 
                    ("female", "Femenino")
                ],
            })
            
        return res


class CustomMyAccount(CustomerPortal):
    @http.route(["/my/account"], type="http", auth="user", website=True)
    def account(self, redirect=None, **post):
        if request.httprequest.method == "POST":
            user = request.env.user
            user_dict = {}

            # Validación de campos obligatorios
            mandatory_checks = {
                "Cédula/RIF": ["vat"],
                "Sexo": ["custom_sex", "user_sex"],
                "Fecha de nacimiento": ["custom_dob", "user_dob"],
                "País": ["custom_country_id", "country_id", "user_country_id"],
                "Estado": ["custom_state_id", "state_id", "user_state_id"],
                "Nivel Educativo": ["edu_sel", "user_edu_sel"],
                "Situación Laboral": ["work_state", "user_work_state"],
                "Ocupación": ["ocupation_sel", "user_ocupation_sel"],
                "Ente de Adscripción": ["entity_sel", "user_entity_sel"],
            }

            for label, keys in mandatory_checks.items():
                if not any(post.get(key) for key in keys):
                     raise ValidationError(f"El campo '{label}' es obligatorio.")
            
            # Lista de campos personalizados a extraer y remover de 'post'
            custom_fields = [
                "vat", "custom_sex", "user_sex", "custom_dob", "user_dob", 
                "custom_country_id", "country_id", "custom_state_id", "state_id", 
                "custom_parish_id", "parish_id", "custom_municipality_id", "municipality_id",
                "custom_ethnic_group_id", "ethnic_group_id",
                "edu_sel", "user_edu_sel", "edu_status_sel", "user_edu_status_sel", 
                "work_state", "user_work_state", 
                "ocupation_sel", "user_ocupation_sel", 
                "entity_sel", "user_entity_sel", 
                "referal_sel"
            ]
            
            # Mapeo de campos del formulario a campos del modelo res.users
            # Form field -> Model field
            field_map = {
                "vat": "vat",
                "custom_sex": "custom_sex",
                "user_sex": "custom_sex",
                "custom_country_id": "custom_country_id",
                "country_id": "custom_country_id",
                "custom_state_id": "custom_state_id",
                "state_id": "custom_state_id",
                "custom_municipality_id": "custom_municipality_id",
                "municipality_id": "custom_municipality_id",
                "custom_parish_id": "custom_parish_id",
                "parish_id": "custom_parish_id",
                "custom_ethnic_group_id": "custom_ethnic_group_id",
                "ethnic_group_id": "custom_ethnic_group_id",
                "edu_sel": "edu_sel",
                "user_edu_sel": "edu_sel",
                "edu_status_sel": "edu_status_sel",
                "user_edu_status_sel": "edu_status_sel",
                "work_state": "work_state",
                "user_work_state": "work_state",
                "ocupation_sel": "ocupation_sel",
                "user_ocupation_sel": "ocupation_sel",
                "entity_sel": "entity_sel",
                "user_entity_sel": "entity_sel",
                "referal_sel": "referal_sel",
            }

            m2o_keys = [
                "custom_country_id", "country_id", "custom_state_id", "state_id",
                "custom_municipality_id", "municipality_id", "custom_parish_id", "parish_id",
                "custom_ethnic_group_id", "ethnic_group_id"
            ]
            
            # Procesar fecha de nacimiento separadamente
            dob_keys = ["custom_dob", "user_dob"]
            for key in dob_keys:
                if key in post:
                    user_dob_str = post.pop(key) # Extraer y remover
                    if user_dob_str:
                        try:
                            user_dob_date = datetime.strptime(user_dob_str, "%Y-%m-%d").date()
                            user_dict["custom_dob"] = user_dob_date
                        except Exception as e:
                            # Log error or ignore
                            pass

            # Procesar resto de campos
            # Campos estándar que NO se deben eliminar de 'post' porque el padre los necesita
            standard_fields = ["vat", "country_id", "state_id", "phone"]
            
            for form_key in custom_fields:
                if form_key in post:
                    if form_key in standard_fields:
                        val = post[form_key] # Solo leer, no eliminar
                    else:
                        val = post.pop(form_key) # Extraer y remover para que super() no falle
                    
                    model_key = field_map.get(form_key)
                    if model_key:
                        if form_key in m2o_keys:
                            if val:
                                try:
                                    user_dict[model_key] = int(val)
                                except ValueError:
                                    pass
                            else:
                                user_dict[model_key] = False
                        else:
                            user_dict[model_key] = val
                        
            # Escribir en el usuario
            if user_dict:
                user.sudo().write(user_dict)

        # return super(CustomMyAccount, self).account(redirect=redirect, **post)
        res = super(CustomMyAccount, self).account(redirect=redirect, **post)

        if hasattr(res, "qcontext"):
            
            muns = request.env["res.country.municipality"].sudo().search([])
            pars = request.env["res.country.parish"].sudo().search([])
            eths = request.env["res.ethnic.group"].sudo().search([('active', '=', True)])
            
            res.qcontext.update({
                "custom_municipality_ids": muns,
                "custom_parish_ids": pars,
                "custom_ethnic_group_ids": eths,
            })

        return res
