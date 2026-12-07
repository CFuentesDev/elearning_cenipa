# -*- coding: utf-8 -*-
{
    'name': 'Gestión Escolar CENIPA',
    'version': '15.0.1.0.0',
    'category': 'eLearning',
    'summary': 'Registro de escuelas, grados, matrícula por género, líneas temáticas y seguimiento de visitas para facilitadores.',
    'description': """
Módulo de Gestión Escolar CENIPA (Odoo 15)
==========================================
* Registro guiado de escuelas vinculadas como contactos nativos (type='school').
* Asignación y autoasignación multi-estado de facilitadores/docentes.
* Gestión de grados filtrados por nivel del plantel (Primaria, Bachillerato o Ambos) con secciones.
* Registro de estudiantes con cálculo automático de niños, niñas y matrícula total.
* Catálogo parametrizable de líneas temáticas y temas con generación automática de visitas.
* Flujo secuencial de confirmación de visitas con observaciones, evidencia fotográfica y próxima fecha.
    """,
    'author': 'CENIPA / Plataforma Educativa',
    'website': 'https://cenipa.gob.ve',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'contacts',
        'mail',
        'web_drivers',
    ],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/school_grade_catalog_data.xml',
        'wizards/school_register_wizard_views.xml',
        'wizards/school_visit_confirm_wizard_views.xml',
        'views/res_partner_views.xml',
        'views/school_thematic_views.xml',
        'views/school_grade_views.xml',
        'views/school_visit_views.xml',
        'views/school_views.xml',
        'views/menu_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'elearning_cenipa_school/static/src/js/school_kanban_button.js',
        ],
        'web.assets_qweb': [
            'elearning_cenipa_school/static/src/xml/school_kanban_button.xml',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
}
