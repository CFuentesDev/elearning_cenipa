# -*- coding: utf-8 -*-
{
    "name": "Custom_Quiz_Elearning",
    "summary": """
        Módulo para almacenar respuestas de Quizzes en Elearning.
    """,
    "description": """
        Módulo para almacenar respuestas de Quizzes en Elearning.
    """,
    "author": "Carlos Fuentes (CFuentes.Dev)",
    "website": "",
    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    "category": "Uncategorized",
    "version": "0.1",
    "license": "LGPL-3",
    # any module necessary for this one to work correctly
    "depends": ["base", "portal", "website_slides", "web_drivers"],
    # always loaded
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'views/slide_quiz_attempt_views.xml',
        'views/slide_slide_views.xml',
        'views/slide_quiz_grade_views.xml',
        'views/website_slides_templates.xml',
        'views/website_slides_project.xml',
        'views/gestion_participantes_cursos.xml',
        'views/gestion_tutores_views.xml',
        'views/grupo_etnico_views.xml',
        'views/solicitud_inscripciones_views.xml',
        'views/custom_portal_courses.xml',
        'views/evaluacion_participantes_views.xml',
        'views/gestion_proyectos_views.xml',
    ],
    "demo": [],
    'assets': {
        'web.assets_frontend': [
            'custom_quiz_elearning/static/src/css/quiz_styles.css',
            'custom_quiz_elearning/static/src/js/quiz_reload.js',
            'custom_quiz_elearning/static/src/js/video_tracker.js',
        ],
    },
}
