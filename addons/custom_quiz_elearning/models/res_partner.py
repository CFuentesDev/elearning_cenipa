# -*- coding: utf-8 -*-
from odoo import models, fields, api

class ResPartner(models.Model):
    _inherit = 'res.partner'

    # Estructura de Nombres Separados (Estilo SAIME / Redinpesca)
    cenipa_first_name = fields.Char(string='Primer Nombre')
    cenipa_middle_name = fields.Char(string='Segundo Nombre')
    cenipa_last_name = fields.Char(string='Primer Apellido')
    cenipa_second_last_name = fields.Char(string='Segundo Apellido')

    # Datos de Contacto de Emergencia
    emergency_contact_name = fields.Char(string='Nombre de Contacto de Emergencia')
    emergency_contact_phone = fields.Char(string='Teléfono de Emergencia')

    # Datos de Perfil Estudiantil CENIPA
    cenipa_id_card_prefix = fields.Selection([
        ('V', 'V- (Venezolano)'),
        ('E', 'E- (Extranjero)'),
        ('P', 'P- (Pasaporte)'),
        ('J', 'J- (Jurídico)'),
    ], string='Tipo de Identificación', default='V')
    cenipa_id_card = fields.Char(string='Número de Cédula / Identificación', index=True)
    cenipa_birthdate = fields.Date(string='Fecha de Nacimiento')
    cenipa_gender = fields.Selection([
        ('male', 'Masculino'),
        ('female', 'Femenino'),
        ('other', 'Otro / Prefiero no decir')
    ], string='Sexo')
    
    cenipa_profession = fields.Char(string='Profesión u Ocupación')
    cenipa_ente_adscripcion = fields.Selection([
        ('mpppa', 'Ministerio del Poder Popular de Pesca y Acuicultura (MPPPA)'),
        ('insopesca', 'Instituto Socialista de la Pesca y Acuicultura (INSOPESCA)'),
        ('corpesca', 'Corporación de Servicios Pesqueros y Acuícolas (CORPESCA)'),
        ('fonpesca', 'Fondo Pesquero y Acuícola de Venezuela (FONPESCA)'),
        ('cenipa', 'Centro Nacional de Investigación de Pesca y Acuicultura (CENIPA)'),
        ('pescalba', 'Empresa Mixta Socialista Pesquera Industrial del Alba (PESCALBA)'),
        ('juventud_pesquera', 'Juventud Pesquera'),
        ('conppa', 'Consejo del Poder Popular de Pescadores y Pescadoras, Acuicultores y Acuicultoras (CONPPA)'),
        ('cooperativa', 'Cooperativa Pesquera / Acuícola'),
        ('movimiento_estudiantil', 'Movimiento Estudiantil'),
        ('consejo_comunal', 'Consejo Comunal / Comuna'),
        ('universidad', 'Universidad / Centro Educativo'),
        ('privado', 'Sector Privado / Particular'),
        ('otro', 'Otro Ente / Institución'),
    ], string='Ente de Adscripción')
    cenipa_institution = fields.Char(string='Institución / Organización / CONPPA')
    cenipa_academic_level = fields.Selection([
        ('bachiller', 'Bachiller'),
        ('tecnico_medio', 'Técnico Medio'),
        ('tsu', 'Técnico Superior Universitario (T.S.U.)'),
        ('universitario', 'Universitario / Licenciado / Ingeniero'),
        ('especialista', 'Especialista'),
        ('magister', 'Magíster / Maestría'),
        ('doctor', 'Doctorado (Ph.D.)'),
        ('otro', 'Otro'),
    ], string='Nivel de Instrucción')

    cenipa_student_document_ids = fields.One2many(
        'cenipa.student.document',
        'partner_id',
        string='Documentos y Recaudos Estudiantiles'
    )
    
    cenipa_documents_approved_count = fields.Integer(
        string='Documentos Aprobados',
        compute='_compute_document_status'
    )
    cenipa_documents_pending_count = fields.Integer(
        string='Documentos Pendientes',
        compute='_compute_document_status'
    )
    cenipa_documents_rejected_count = fields.Integer(
        string='Documentos Rechazados',
        compute='_compute_document_status'
    )

    is_student_profile_completed = fields.Boolean(
        string='Ficha de Estudiante Completada',
        compute='_compute_is_student_profile_completed',
        store=True,
        index=True,
        help='Indica si el estudiante ha completado todos los campos obligatorios requeridos para cursar y certificarse.'
    )

    @api.depends('cenipa_student_document_ids.state')
    def _compute_document_status(self):
        for rec in self:
            docs = rec.cenipa_student_document_ids
            rec.cenipa_documents_approved_count = len(docs.filtered(lambda d: d.state == 'approved'))
            rec.cenipa_documents_pending_count = len(docs.filtered(lambda d: d.state == 'pending'))
            rec.cenipa_documents_rejected_count = len(docs.filtered(lambda d: d.state == 'rejected'))

    @api.depends(
        'name', 'cenipa_first_name', 'cenipa_last_name',
        'vat', 'cenipa_id_card',
        'cenipa_birthdate', 'cenipa_gender',
        'phone', 'mobile',
        'state_id', 'emergency_contact_name', 'emergency_contact_phone',
        'cenipa_ente_adscripcion', 'cenipa_academic_level',
        'user_ids.custom_dob', 'user_ids.custom_sex',
        'user_ids.custom_state_id', 'user_ids.custom_municipality_id',
        'user_ids.custom_parish_id', 'user_ids.entity_sel', 'user_ids.edu_sel'
    )
    def _compute_is_student_profile_completed(self):
        for rec in self:
            user = rec.user_ids[0] if rec.user_ids else (rec.user_id if hasattr(rec, 'user_id') else False)

            has_name = bool((rec.cenipa_first_name and rec.cenipa_last_name) or rec.name)
            has_vat = bool(rec.cenipa_id_card or rec.vat)
            has_dob = bool(rec.cenipa_birthdate or (user and user.custom_dob))
            has_gender = bool(rec.cenipa_gender or (user and user.custom_sex))
            has_phone = bool(rec.phone or rec.mobile)
            has_state = bool(rec.state_id or (user and user.custom_state_id))
            has_municipality = bool(
                (hasattr(rec, 'user_municipality_id') and rec.user_municipality_id) or
                (user and hasattr(user, 'custom_municipality_id') and user.custom_municipality_id)
            )
            has_parish = bool(
                (hasattr(rec, 'user_parish_id') and rec.user_parish_id) or
                (user and hasattr(user, 'custom_parish_id') and user.custom_parish_id)
            )
            has_entity = bool(
                rec.cenipa_ente_adscripcion or
                (hasattr(rec, 'user_entity_sel') and rec.user_entity_sel) or
                (user and hasattr(user, 'entity_sel') and user.entity_sel)
            )
            has_academic = bool(
                rec.cenipa_academic_level or
                (user and hasattr(user, 'edu_sel') and user.edu_sel)
            )
            has_emergency = bool(rec.emergency_contact_name and rec.emergency_contact_phone)

            rec.is_student_profile_completed = bool(
                has_name and has_vat and has_dob and has_gender and has_phone and
                has_state and has_municipality and has_parish and
                has_entity and has_academic and has_emergency
            )
