# -*- coding: utf-8 -*-
{
    "name": "web_drivers",
    "summary": """
        Este modulo tiene como proposito ofrecer Controladores para el Website
    """,
    "description": """
        Controladores para el Website
    """,
    "author": "Carlos Fuentes (CFuentes.Dev)",
    "website": "",
    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    "category": "Uncategorized",
    "version": "15.0.0.2.0",
    # any module necessary for this one to work correctly
    "depends": ["base", "website", "website_slides","portal", "auth_signup"],
    # always loaded
    "data": [
        "security/ir.model.access.csv",
        "views/templates.xml",
        "views/views_extensions.xml",
        "data/res.country.state.csv",
        "data/res.country.municipality.csv",
        "data/res.country.parish.csv",
    ],
    "demo": [],
}
