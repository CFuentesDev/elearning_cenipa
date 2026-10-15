# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError
from odoo.http import request
import re
from ..validation import validate_model_values


# class web_drivers(models.Model):
#     _name = 'web_drivers.web_drivers'
#     _description = 'web_drivers.web_drivers'

#     name = fields.Char()
#     value = fields.Integer()
#     value2 = fields.Float(compute="_value_pc", store=True)
#     description = fields.Text()
#
#     @api.depends('value')
#     def _value_pc(self):
#         for record in self:
#             record.value2 = float(record.value) / 100

class ResEthnicGroup(models.Model):
    _name = "res.ethnic.group"
    _description = "Grupo Étnico"
    
    name = fields.Char(string="Nombre del Grupo Étnico", required=True)
    active = fields.Boolean(default=True, string="Activo")


class ResUsers(models.Model):
    _inherit = "res.users"

    custom_sex = fields.Selection([("male", "Masculino"), ("female", "Femenino")])
    custom_dob = fields.Date(string="Fecha de nacimiento")
    age = fields.Integer(string="Edad", compute="_compute_age")

    @api.constrains("custom_dob")
    def _check_logical_dob(self):
        today = fields.Date.today()
        
        for record in self:
            if record.custom_dob:
                if record.custom_dob >= today:
                    raise ValidationError("Error: La fecha de nacimiento no puede ser hoy ni estar en el futuro.")
                
                if record.custom_dob.year < (today.year - 120):
                    raise ValidationError("Error: La fecha ingresada es inválida. El usuario no puede tener más de 120 años.")
                
                if record.custom_dob.year > (today.year - 10):
                    raise ValidationError("Error: El usuario debe tener al menos 10 años de edad para registrarse en el portal.")


    @api.depends("custom_dob")
    def _compute_age(self):
        today = fields.Date.today()
        for record in self:
            if record.custom_dob:
                dob = record.custom_dob
                # Calculate age based on year difference, subtracting 1 if birthday hasn't happened yet this year
                record.age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
            else:
                record.age = 0

    custom_country_id = fields.Many2one(
        "res.country",
        string="Country",
        ondelete="restrict",
        default=lambda self: self.env.ref("base.ve"),
    )
    custom_state_id = fields.Many2one(
        "res.country.state",
        string="Estado",
        domain="[('country_id', '=?', custom_country_id)]",
    )
    secondary_state_ids = fields.Many2many(
        "res.country.state",
        "res_users_secondary_state_rel",
        "user_id",
        "state_id",
        string="Estados Secundarios",
        domain="[('country_id', '=?', custom_country_id), ('id', '!=', custom_state_id)]",
    )

    custom_municipality_id = fields.Many2one(
        "res.country.municipality",
        string="Municipio",
        domain="[('state_id', '=?', custom_state_id)]",
    )
    custom_parish_id = fields.Many2one(
        "res.country.parish",
        string="Parroquia",
        domain="[('municipality_id', '=?', custom_municipality_id)]",
    )

    custom_ethnic_group_id = fields.Many2one(
        "res.ethnic.group",
        string="Grupo Étnico",
    )

    edu_sel = fields.Selection(
        [
            ("no_education", "Sin escolaridad"),
            ("pre_school", "Educación Pre Escolar"),
            ("primary_education", "Educación Básica (Primaria)"),
            ("general_secondary", "Educación Media General (1ero a 3er año de Bachillerato)"),
            ("diversified_secondary", "Educación Diversificada (4to a 6to año)"),
            ("undergraduate", "Educación Universitaria Pregrado (TSU, Licenciado o Ingeniero)"),
            (
                "postgraduate",
                "Educación Universitaria Postgrado (Especialización Técnica, Especialización, Maestría o Doctorado)",
            ),
        ]
    )

    edu_status_sel = fields.Selection(
        [
            ("finished", "Culminado"),
            ("unfinished", "No culminado"),
        ],
        string="Estatus Educacional"
    )

    work_state = fields.Selection(
        [
            ("public_employee", "Empleado Institución Pública"),
            ("private_employee", "Empleado Institución Privada"),
            ("self_employed", "Trabajo Independiente"),
            ("unemployed", "Desempleado"),
        ]
    )

    ocupation_sel = fields.Selection(
        [
            ("student", "Estudiante"),
            ("teacher", "Docente"),
            ("scientific_researcher", "Investigador Científico"),
            ("fisherman", "Pescador"),
            ("aquaculturist", "Acuicultor"),
            ("public_servant", "Servidor Público"),
            ("freelance_professional", "Profesional Libre Ejercicio"),
            ("other", "Otro"),
        ]
    )

    entity_sel = fields.Selection(
        [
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
            ("consejo_comunal", "Consejo Comunal"),
        ]
    )

    referal_sel = fields.Selection(
        [
            ("social_network", "Redes Sociales del MPPPA y entes adscritos"),
            ("telecom", "Medios de comunicación (radio, prensa, web)"),
            ("chat_apps", "Canales informativos de Whatsapp, Telegram, otros"),
        ]
    )

    doc_type = fields.Selection(
        [("V", "V"), ("E", "E"), ("J", "J"), ("RIF", "RIF")],
        string="Tipo de Documento",
        default="V"
    )

    # 2. Validaciones de unicidad
    @api.constrains("vat")
    def _check_unique_vat(self):
        for user in self:
            if user.vat and self.search_count([("vat", "=", user.vat), ("id", "!=", user.id)]) > 0:
                raise ValidationError("Ya existe un usuario registrado con esta Cédula.")

    @api.constrains("phone")
    def _check_unique_phone(self):
        for user in self:
            if user.phone and self.search_count([("phone", "=", user.phone), ("id", "!=", user.id)]) > 0:
                raise ValidationError("Ya existe un usuario registrado con este Teléfono.")

    @api.model
    def _signup_create_user(self, values):
        """ Interceptamos la creación del usuario web para inyectar nuestros campos """
        if request and hasattr(request, 'params'):
            
            vat = request.params.get('vat')
            phone = request.params.get('phone')
            if vat:
                values['vat'] = re.sub(r'[\s\.]', '', vat)
            if phone:
                values['phone'] = re.sub(r'[\s\.]', '', phone)

            text_fields = [
                'doc_type', 'custom_sex', 'custom_dob', 'edu_sel', 'edu_status_sel',
                'work_state', 'ocupation_sel', 'entity_sel', 'referal_sel'
            ]
            for field in text_fields:
                val = request.params.get(field)
                if val:
                    values[field] = val

            m2o_fields = ['custom_country_id', 
                          'custom_state_id', 
                          'custom_municipality_id', 
                          'custom_parish_id', 
                          'custom_ethnic_group_id']
            for field in m2o_fields:
                val = request.params.get(field)
                if val:
                    try:
                        values[field] = int(val)
                    except ValueError:
                        pass 
                        
        try:
            validate_model_values(self.env, 'res.users', {
                k: v for k, v in values.items() if self._fields.get(k) and self._fields[k].type not in ('many2many', 'one2many')
            })
        except ValueError as error:
            raise ValidationError(str(error)) from None
        user = super(ResUsers, self)._signup_create_user(values)
        if user and user.partner_id:
            partner_vals = {}
            if values.get('vat'):
                partner_vals['vat'] = values['vat']
                if hasattr(user.partner_id, 'cenipa_id_card'):
                    partner_vals['cenipa_id_card'] = values['vat']
            if values.get('doc_type') and hasattr(user.partner_id, 'cenipa_id_card_prefix'):
                partner_vals['cenipa_id_card_prefix'] = values['doc_type']

            full_name = (values.get('name') or user.name or '').strip()
            if full_name and hasattr(user.partner_id, 'cenipa_first_name') and not user.partner_id.cenipa_first_name:
                parts = full_name.split()
                if len(parts) == 1:
                    partner_vals['cenipa_first_name'] = parts[0]
                elif len(parts) == 2:
                    partner_vals['cenipa_first_name'] = parts[0]
                    partner_vals['cenipa_last_name'] = parts[1]
                elif len(parts) == 3:
                    partner_vals['cenipa_first_name'] = parts[0]
                    partner_vals['cenipa_last_name'] = parts[1]
                    partner_vals['cenipa_second_last_name'] = parts[2]
                elif len(parts) >= 4:
                    partner_vals['cenipa_first_name'] = parts[0]
                    partner_vals['cenipa_middle_name'] = parts[1]
                    partner_vals['cenipa_last_name'] = parts[2]
                    partner_vals['cenipa_second_last_name'] = " ".join(parts[3:])

            if partner_vals:
                user.partner_id.sudo().write(partner_vals)
        return user


class ResPartner(models.Model):
    _inherit = "res.partner"

    user_id = fields.Many2one("res.users", compute="_compute_user_id", search="_search_user_id", store=False)

    def _compute_user_id(self):
        for partner in self:
            partner.user_id = partner.user_ids[0] if partner.user_ids else False

    def _search_user_id(self, operator, value):
        return [("user_ids", operator, value)]

    user_country_id = fields.Many2one(
        "res.country",
        string="País del Usuario",
        related="user_id.custom_country_id", 
        readonly=False,  
    )
    user_state_id = fields.Many2one(
        "res.country.state",
        string="Estado del Usuario",
        related="user_id.custom_state_id",
        domain="[('country_id', '=?', user_country_id)]",
        readonly=False,
    )
    user_municipality_id = fields.Many2one(
        "res.country.municipality",
        string="Municipio del Usuario",
        related="user_id.custom_municipality_id",
        readonly=False,
    )
    user_parish_id = fields.Many2one(
        "res.country.parish",
        string="Parroquia del Usuario",
        related="user_id.custom_parish_id",
        readonly=False,
    )
    user_ethnic_group_id = fields.Many2one(
        "res.ethnic.group",
        string="Grupo Étnico",
        related="user_id.custom_ethnic_group_id",
        readonly=False,
    )
    # Campos de Selección (uso del campo related)
    user_sex = fields.Selection(
        related="user_id.custom_sex",
        string="Sexo",
        readonly=False,
    )
    user_edu_sel = fields.Selection(
        related="user_id.edu_sel",
        string="Educación",
        readonly=False,
    )
    user_edu_status_sel = fields.Selection(
        related="user_id.edu_status_sel",
        string="Estatus Educacional",
        readonly=False,
    )
    user_work_state = fields.Selection(
        related="user_id.work_state",
        string="Estatus Laboral",
        readonly=False,
    )
    user_ocupation_sel = fields.Selection(
        related="user_id.ocupation_sel",
        string="Ocupación",
        readonly=False,
    )
    user_entity_sel = fields.Selection(
        related="user_id.entity_sel",
        string="Ente de Adscripción",
        readonly=False,
    )
    # Date
    user_dob = fields.Date(string="Fecha Nacimiento del Usuario", related="user_id.custom_dob", readonly=False)
    user_age = fields.Integer(
        string="Edad del Usuario",
        related="user_id.age", 
        readonly=True,
        store=False,  
    )

    # Y así sucesivamente para todos los campos:
    # user_age = fields.Integer(related='user_id.age')
    # user_sex = fields.Selection(related='user_id.custom_sex')

    @api.constrains('vat', 'country_id')
    def check_vat(self):
        # Overridden to disable VAT validation
        pass


class WebDriverSideChannel(models.Model):
    _inherit = "slide.channel.partner"
    _description = "web_drivers.side_channel"

    partner_user_id = fields.Many2one(
        'res.users', 
        string="Usuario", 
        related="partner_id.user_id", 
        readonly=True
    )

    partner_id_vat = fields.Char(string="VAT", related="partner_id.vat", readonly=False)

    # Campos para la vista Tree
    partner_birthdate = fields.Date(string="Fecha de Nacimiento", related="partner_id.user_dob", readonly=False)
    partner_state_id = fields.Many2one(
        'res.country.state', 
        string="Estado", 
        related="partner_id.user_state_id", 
        readonly=False,
        domain="[('country_id', '=?', partner_country_id)]"
    )
    partner_municipality_id = fields.Many2one(
        'res.country.municipality', 
        string="Municipio", 
        related="partner_id.user_municipality_id", 
        readonly=False,
        domain="[('state_id', '=?', partner_state_id)]"
    )
    partner_parish_id = fields.Many2one(
        'res.country.parish', 
        string="Parroquia", 
        related="partner_id.user_parish_id", 
        readonly=False,
        domain="[('municipality_id', '=?', partner_municipality_id)]"
    )
    partner_ethnic_group_id = fields.Many2one(
        "res.ethnic.group",
        string="Grupo Étnico",
        related="partner_id.user_ethnic_group_id", 
        readonly=False,
    )
    partner_phone = fields.Char(string="Teléfono", related="partner_id.phone", readonly=False)
    
    # Campos adicionales para replicar la vista Form (Cabecera)
    partner_image_1920 = fields.Image(related="partner_id.image_1920")
    partner_street = fields.Char(related="partner_id.street", readonly=False)
    partner_city = fields.Char(related="partner_id.city", readonly=False)
    partner_country_id = fields.Many2one('res.country', related="partner_id.user_country_id", readonly=False)
    partner_zip = fields.Char(related="partner_id.zip")
    partner_function = fields.Char(string="Puesto de trabajo", related="partner_id.function", readonly=False)
    partner_mobile = fields.Char(string="Móvil", related="partner_id.mobile", readonly=False)
    partner_website = fields.Char(string="Sitio web", related="partner_id.website")
    partner_title = fields.Many2one('res.partner.title', string="Título", related="partner_id.title")
    partner_category_id = fields.Many2many('res.partner.category', string="Etiquetas", related="partner_id.category_id")
    
    # Campos para la pestaña "Datos Personales"
    partner_edad = fields.Integer(string="Edad", related="partner_id.user_age", readonly=True)
    partner_sexo = fields.Selection(string="Sexo", related="partner_id.user_sex", readonly=False)
    partner_educacion = fields.Selection(string="Educación", related="partner_id.user_edu_sel", readonly=False)
    partner_estatus_educacional = fields.Selection(string="Estatus Educacional", related="partner_id.user_edu_status_sel", readonly=False)
    partner_ocupacion = fields.Selection(string="Ocupación", related="partner_id.user_ocupation_sel", readonly=False)
    partner_ente_adscripcion = fields.Selection(string="Ente de adscripción", related="partner_id.user_entity_sel", readonly=False)
    partner_estatus_laboral = fields.Selection(string="Estatus Laboral", related="partner_id.user_work_state", readonly=False)

    def name_get(self):
        result = []
        for record in self:
            nombre = record.partner_id.name if record.partner_id else "Participante Desconocido"
            
            if record.partner_id_vat:
                nombre = f"{nombre} ({record.partner_id_vat})"
                
            result.append((record.id, nombre))
        return result
