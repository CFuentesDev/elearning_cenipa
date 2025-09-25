# -*- coding: utf-8 -*-

from odoo import models, fields, api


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


class ResUsers(models.Model):
    _inherit = "res.users"

    custom_sex = fields.Selection([("male", "Masculino"), ("female", "Femenino")])
    custom_dob = fields.Date(string="Fecha de nacimiento")
    age = fields.Integer(string="Edad", compute="_compute_age")

    @api.depends("custom_dob")
    def _compute_age(self):
        for record in self:
            if record.custom_dob:
                record.age = fields.Date.today().year - record.custom_dob.year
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
        domain="[('country_id', '=?', country_id)]",
    )
    custom_municipality_id = fields.Many2one(
        "res.country.municipality",
        string="Municipio",
        domain="[('state_id', '=?', state_id)]",
    )
    custom_parish_id = fields.Many2one(
        "res.country.parish",
        string="Parroquia",
        domain="[('municipality_id', '=?', municipality_id)]",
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


class WebDriverSideChannel(models.Model):
    _inherit = "slide.channel.partner"
    _description = "web_drivers.side_channel"

    partner_id_vat = fields.Char(string="VAT", related="partner_id.vat")
