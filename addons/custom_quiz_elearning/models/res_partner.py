# -*- coding: utf-8 -*-
from odoo import models, fields, api

class ResPartner(models.Model):
    _inherit = 'res.partner'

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
    ], string='Género')
    
    cenipa_profession = fields.Char(string='Profesión u Ocupación')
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

    @api.depends('cenipa_student_document_ids.state')
    def _compute_document_status(self):
        for rec in self:
            docs = rec.cenipa_student_document_ids
            rec.cenipa_documents_approved_count = len(docs.filtered(lambda d: d.state == 'approved'))
            rec.cenipa_documents_pending_count = len(docs.filtered(lambda d: d.state == 'pending'))
            rec.cenipa_documents_rejected_count = len(docs.filtered(lambda d: d.state == 'rejected'))
