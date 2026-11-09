# -*- coding: utf-8 -*-
{
    'name': 'Actas de Calificaciones eLearning (UBV / CENIPA)',
    'version': '15.0.1.0.0',
    'category': 'eLearning',
    'summary': 'Generación y exportación de Actas de Calificaciones oficiales para cursos y clases en formato institucional UBV (.xls)',
    'description': """
Módulo de Actas de Calificaciones para eLearning (Odoo 15)
==========================================================
Este módulo permite gestionar y emitir actas oficiales de calificaciones a partir de los cursos y clases/unidades curriculares de eLearning:

Características:
----------------
* Vistas independientes con menú principal dedicado "Actas de Calificaciones" y acceso directo en eLearning.
* Selección de Curso (slide.channel) y Clase / Unidad Curricular (slide.slide).
* Carga automática de los estudiantes inscritos con sus notas (compatible con slide.quiz.grade de custom_quiz_elearning y notas nativas de website_slides).
* Conversión automática de notas numéricas a palabras en español (0-20, ej: 18.0 -> "DIECIOCHO").
* Cálculo automático de estadísticas oficiales: aprobados, reprobados, inasistencias y retirados.
* Exportación fiel al formato oficial institucional notasubvformato.xls (encabezados, firmas, notas legales, estilos, tipografías y anchos de columna).
* Compatible con Odoo 15.
    """,
    'author': 'CENIPA / Plataforma Educativa',
    'website': 'https://cenipa.gob.ve',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'mail',
        'website_slides',
    ],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/ir_sequence_data.xml',
        'views/grade_acta_views.xml',
        'views/grade_acta_line_views.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}
