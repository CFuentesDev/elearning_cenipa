# -*- coding: utf-8 -*-
{
    "name": "Custom_Certificate",
    "summary": """
        Este modulo tiene como proposito ofrecer plantillas alternativa para los certificados de los cursos del website.
    """,
    "description": """
        Certificados alternativos para Elearning.
    """,
    "author": "Carlos Fuentes (CFuentes.Dev)",
    "website": "",
    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    "category": "Uncategorized",
    "version": "0.1",
    # any module necessary for this one to work correctly
    "depends": ["survey", "website_slides"],
    # always loaded
    'data': [
        'views/survey_report_templates.xml',
    ],
    'assets': {
        'web.report_assets_common': [
            'custom_certificate/static/src/css/report_styles.css',
        ],
    },
    "demo": [],
}
