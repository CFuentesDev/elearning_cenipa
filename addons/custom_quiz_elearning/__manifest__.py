# -*- coding: utf-8 -*-
{
    "name": "Custom_Quiz_Elearning",
    "summary": """
        Módulo para almacenar respuestas de Quizzes en Elearning, Portal del Estudiante y Gestión de Recaudos.
    """,
    "description": """
        Módulo para almacenar respuestas de Quizzes en Elearning, Portal Integral del Estudiante y Gestión de Documentos.
    """,
    "author": "Carlos Fuentes (CFuentes.Dev)",
    "website": "",
    "category": "eLearning",
    "version": "0.3",
    "license": "LGPL-3",
    "depends": ["base", "portal", "website_slides", "web_drivers", "contacts", "mail"],
    "data": [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/student_document_data.xml',
        'data/cenipa_exchange_rate_data.xml',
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
        'reports/slide_project_report.xml',
        'views/gestion_proyectos_views.xml',
        'views/cenipa_exchange_rate_views.xml',
        'views/slide_project_catalogs_views.xml',
        'views/slide_project_form_views.xml',
        'views/student_document_views.xml',
        'views/portal_student_templates.xml',
        'views/login_templates.xml',
    ],
    "demo": [],
    'assets': {
        'web.assets_backend': [
            'custom_quiz_elearning/static/src/css/search_panel.css',
            'custom_quiz_elearning/static/src/js/search_panel_tooltip.js',
        ],
        'web.assets_frontend': [
            'custom_quiz_elearning/static/src/css/quiz_styles.css',
            'custom_quiz_elearning/static/src/css/dynamic_form.css',
            'custom_quiz_elearning/static/src/js/quiz_reload.js',
            'custom_quiz_elearning/static/src/js/video_tracker.js',
            'custom_quiz_elearning/static/src/js/dynamic_project_form.js',
        ],
        'web.assets_qweb': [
            'custom_quiz_elearning/static/src/xml/dynamic_project_form_templates.xml',
        ],
    },
}
