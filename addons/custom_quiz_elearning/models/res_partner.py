# -*- coding: utf-8 -*-
from odoo import models, fields, api, exceptions, _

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

    def get_missing_student_profile_fields(self):
        """Retorna una lista con las etiquetas amigables de los campos obligatorios pendientes por completar."""
        self.ensure_one()
        user = self.user_ids[0] if self.user_ids else (self.user_id if hasattr(self, 'user_id') else False)
        missing = []

        # 1. Nombres y Apellidos
        if not ((self.cenipa_first_name and self.cenipa_last_name) or self.name):
            missing.append('Nombres y Apellidos')

        # 2. Cédula
        if not (self.cenipa_id_card or self.vat):
            missing.append('Cédula de Identidad')

        # 3. Fecha de Nacimiento
        if not (self.cenipa_birthdate or (user and user.custom_dob)):
            missing.append('Fecha de Nacimiento')

        # 4. Sexo
        if not (self.cenipa_gender or (user and user.custom_sex)):
            missing.append('Sexo')

        # 5. Teléfono
        if not (self.phone or self.mobile):
            missing.append('Teléfono Principal')

        # 6. Estado
        if not (self.state_id or (user and user.custom_state_id)):
            missing.append('Estado / Región')

        # 7. Municipio
        has_muni = bool(
            (hasattr(self, 'user_municipality_id') and self.user_municipality_id) or
            (user and hasattr(user, 'custom_municipality_id') and user.custom_municipality_id)
        )
        if not has_muni:
            missing.append('Municipio')

        # 8. Parroquia
        has_parish = bool(
            (hasattr(self, 'user_parish_id') and self.user_parish_id) or
            (user and hasattr(user, 'custom_parish_id') and user.custom_parish_id)
        )
        if not has_parish:
            missing.append('Parroquia')

        # 9. Ente de Adscripción
        has_entity = bool(
            self.cenipa_ente_adscripcion or
            (hasattr(self, 'user_entity_sel') and self.user_entity_sel) or
            (user and hasattr(user, 'entity_sel') and user.entity_sel)
        )
        if not has_entity:
            missing.append('Ente de Adscripción')

        # 10. Nivel de Instrucción
        has_academic = bool(
            self.cenipa_academic_level or
            (user and hasattr(user, 'edu_sel') and user.edu_sel)
        )
        if not has_academic:
            missing.append('Nivel de Instrucción')

        # 11. Contacto de Emergencia
        if not (self.emergency_contact_name and self.emergency_contact_phone):
            missing.append('Contacto de Emergencia')

        return missing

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
            rec.is_student_profile_completed = len(rec.get_missing_student_profile_fields()) == 0

    def action_download_student_dossier(self):
        """Descarga el expediente digital completo (ZIP) del contacto / estudiante."""
        self.ensure_one()
        docs = self.cenipa_student_document_ids.filtered(lambda d: d.attachment_id and d.attachment_id.datas)
        if not docs:
            raise exceptions.UserError(_("El estudiante %s no tiene documentos adjuntos con archivos disponibles para descargar.") % self.name)
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/student_documents/download_dossier?partner_ids={self.id}',
            'target': 'self',
        }

