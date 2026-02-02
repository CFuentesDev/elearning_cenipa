# -*- coding: utf-8 -*-
{
    "name": "auth_login_case_insensitive",
    "summary": """
        auth_login_case_insensitive
    """,
    "description": """
        auth_login_case_insensitive:
            - Login with case insensitive.
    """,
    "author": "Carlos Fuentes (CFuentes.Dev)",
    "website": "",
    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    "category": "Authentication",
    "version": "15.0.1.0.0",
    "license": "LGPL-3",
    # any module necessary for this one to work correctly
    "depends": ["base"],
    # always loaded
    'data': [
        # 'security/ir.model.access.csv',
    ],
    "demo": [],
    "post_init_hook": "post_init_hook",
}
