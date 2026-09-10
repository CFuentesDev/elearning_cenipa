from odoo import models, fields, api, _
from odoo.exceptions import AccessError


def _check_territory_mutation(env):
    """
    Bloquea estrictamente cualquier intento de creación, edición o eliminación
    de datos toponímicos (estados, municipios, parroquias) a todos los usuarios,
    excepto si se ejecuta en modo superusuario o con el rol de Administrador de Ajustes (base.group_system).
    """
    if not (env.is_superuser() or env.user.has_group('base.group_system')):
        raise AccessError(
            _("Acción no permitida: Los estados, municipios y parroquias son datos maestros protegidos del sistema y ningún usuario tiene permisos para crearlos, modificarlos o eliminarlos.")
        )


class ResState(models.Model):
    _inherit = "res.country.state"
    _description = "Registro State"

    name = fields.Char()
    cne_state_code = fields.Char(string="ID del Estado")
    country_id = fields.Many2one("res.country", string="country")

    @api.model_create_multi
    def create(self, vals_list):
        _check_territory_mutation(self.env)
        return super().create(vals_list)

    def write(self, vals):
        _check_territory_mutation(self.env)
        return super().write(vals)

    def unlink(self):
        _check_territory_mutation(self.env)
        return super().unlink()


class ResMunicipality(models.Model):
    _name = "res.country.municipality"
    _description = "Registro Municipality"

    name = fields.Char()
    cne_municipality_code = fields.Char(string="ID del Municipio")
    state_id = fields.Many2one("res.country.state", string="Estado")

    @api.model_create_multi
    def create(self, vals_list):
        _check_territory_mutation(self.env)
        return super().create(vals_list)

    def write(self, vals):
        _check_territory_mutation(self.env)
        return super().write(vals)

    def unlink(self):
        _check_territory_mutation(self.env)
        return super().unlink()


class ResParish(models.Model):
    _name = "res.country.parish"
    _description = "Registro Parish"

    name = fields.Char()
    cne_parish_code = fields.Char(string="ID de la Parroquia")
    municipality_id = fields.Many2one("res.country.municipality", string="municipality")

    @api.model_create_multi
    def create(self, vals_list):
        _check_territory_mutation(self.env)
        return super().create(vals_list)

    def write(self, vals):
        _check_territory_mutation(self.env)
        return super().write(vals)

    def unlink(self):
        _check_territory_mutation(self.env)
        return super().unlink()
