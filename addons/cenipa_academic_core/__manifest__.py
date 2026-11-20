# -*- coding: utf-8 -*-
{
    'name': 'CENIPA Campus — Catálogo Académico y Pensum',
    'version': '18.0.1.0.0',
    'category': 'Education/Campus',
    'summary': 'Núcleo institucional del Campus Universitario: sedes, facultades, programas, pensum versionado, materias, prelaciones y equivalencias.',
    'author': 'CENIPA',
    'license': 'LGPL-3',
    'depends': ['base', 'mail'],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/academic_seed_data.xml',
        'views/academic_institution_views.xml',
        'views/academic_subject_views.xml',
        'views/academic_program_views.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}

