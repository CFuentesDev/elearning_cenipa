# -*- coding: utf-8 -*-
from odoo import models, api, _

class ResUsers(models.Model):
    _inherit = 'res.users'

    _sql_constraints = [
        ('login_lowercase_check', 'CHECK(login = LOWER(login))', 'The login must be in lowercase!'),
    ]

    @api.model
    def create(self, vals):
        if vals.get('login'):
            vals['login'] = vals['login'].lower()
        return super(ResUsers, self).create(vals)

    def write(self, vals):
        if vals.get('login'):
            vals['login'] = vals['login'].lower()
        return super(ResUsers, self).write(vals)

    @classmethod
    def _login(cls, db, login, password, user_agent_env):
        if login:
            login = login.lower()
        return super(ResUsers, cls)._login(db, login, password, user_agent_env)
