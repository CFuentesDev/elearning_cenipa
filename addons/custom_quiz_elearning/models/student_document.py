# -*- coding: utf-8 -*-
from odoo import models, fields, api, exceptions, _

class CenipaStudentDocumentType(models.Model):
    _name = 'cenipa.student.document.type'
    _description = 'Tipo de Documento / Recaudo Estudiantil CENIPA'
    _order = 'sequence, name'

    name = fields.Char(string='Nombre del Documento', required=True, translate=True)
    code = fields.Char(string='Código Único', required=True)
    sequence = fields.Integer(string='Secuencia', default=10)
    is_required = fields.Boolean(string='Obligatorio para Estudiantes', default=True)
    description = fields.Text(string='Instrucciones / Descripción', translate=True)
    allowed_extensions = fields.Char(string='Extensiones Permitidas', default='pdf,png,jpg,jpeg',
                                     help='Separadas por coma: ej. pdf,png,jpg,jpeg')
    max_size_mb = fields.Float(string='Tamaño Máximo (MB)', default=5.0)

    _sql_constraints = [
        ('code_unique', 'unique(code)', 'El código del tipo de documento debe ser único.'),
    ]


class CenipaStudentDocument(models.Model):
    _name = 'cenipa.student.document'
    _description = 'Documento Probatorio de Estudiante CENIPA'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'upload_date desc, id desc'

    partner_id = fields.Many2one('res.partner', string='Estudiante / Participante', required=True, ondelete='cascade', index=True, tracking=True)
    document_type_id = fields.Many2one('cenipa.student.document.type', string='Tipo de Documento', required=True, index=True, tracking=True)
    attachment_id = fields.Many2one('ir.attachment', string='Archivo Adjunto', required=True, ondelete='cascade')
    
    attachment_datas = fields.Binary(related='attachment_id.datas', string='Datos del Archivo', readonly=True)
    attachment_mimetype = fields.Char(related='attachment_id.mimetype', string='Tipo MIME', readonly=True)
    file_name = fields.Char(related='attachment_id.name', string='Nombre del Archivo', readonly=True)
    file_size = fields.Integer(related='attachment_id.file_size', string='Tamaño (Bytes)', readonly=True)
    
    partner_state_id = fields.Many2one(
        'res.country.state',
        string='Estado / Región',
        related='partner_id.state_id',
        store=True,
        index=True
    )
    partner_vat = fields.Char(
        string='Cédula / Identificación',
        compute='_compute_partner_vat',
        store=True,
        index=True
    )
    channel_ids = fields.Many2many(
        'slide.channel',
        string='Cursos Inscritos',
        compute='_compute_channel_ids',
        search='_search_channel_ids',
        readonly=True
    )
    
    upload_date = fields.Datetime(string='Fecha de Carga', default=fields.Datetime.now, readonly=True)
    state = fields.Selection([
        ('pending', 'En Revisión'),
        ('approved', 'Aprobado'),
        ('rejected', 'Rechazado'),
    ], string='Estado', default='pending', tracking=True, index=True)
    
    rejection_reason = fields.Text(string='Motivo de Rechazo / Observación', tracking=True)
    reviewed_by = fields.Many2one('res.users', string='Revisado por', readonly=True)
    review_date = fields.Datetime(string='Fecha de Revisión', readonly=True)

    @api.depends('partner_id.cenipa_id_card', 'partner_id.vat')
    def _compute_partner_vat(self):
        for rec in self:
            rec.partner_vat = rec.partner_id.cenipa_id_card or rec.partner_id.vat or ''

    @api.depends('partner_id')
    def _compute_channel_ids(self):
        for rec in self:
            if rec.partner_id:
                rec.channel_ids = self.env['slide.channel.partner'].sudo().search([
                    ('partner_id', '=', rec.partner_id.id)
                ]).mapped('channel_id')
            else:
                rec.channel_ids = False

    def _search_channel_ids(self, operator, value):
        channel_partners = self.env['slide.channel.partner'].sudo().search([('channel_id', operator, value)])
        return [('partner_id', 'in', channel_partners.mapped('partner_id').ids)]

    def action_approve(self):
        for rec in self:
            rec.write({
                'state': 'approved',
                'reviewed_by': self.env.user.id,
                'review_date': fields.Datetime.now(),
                'rejection_reason': False
            })
            rec.message_post(
                body=_("✅ Documento <b>%s</b> aprobado exitosamente por %s.") % (rec.document_type_id.name, self.env.user.name),
                subtype_xmlid="mail.mt_note"
            )

    def action_reject(self, reason=None):
        for rec in self:
            motivo = reason or rec.rejection_reason
            if not motivo:
                raise exceptions.UserError(_("Por favor especifique el motivo del rechazo para que el estudiante pueda corregir el documento."))
            rec.write({
                'state': 'rejected',
                'rejection_reason': motivo,
                'reviewed_by': self.env.user.id,
                'review_date': fields.Datetime.now()
            })
            rec.message_post(
                body=_("❌ Documento <b>%s</b> rechazado. Motivo: %s") % (rec.document_type_id.name, motivo),
                subtype_xmlid="mail.mt_note"
            )

    def action_reset_pending(self):
        for rec in self:
            rec.write({
                'state': 'pending',
                'rejection_reason': False,
                'reviewed_by': False,
                'review_date': False
            })

    def action_download_document(self):
        self.ensure_one()
        if not self.attachment_id:
            raise exceptions.UserError(_("No hay ningún archivo adjunto asociado a este documento."))
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{self.attachment_id.id}?download=true',
            'target': 'self',
        }

    def action_download_student_dossier(self):
        """Descarga el expediente completo (ZIP) del estudiante de este documento."""
        self.ensure_one()
        docs = self.partner_id.student_document_ids.filtered(lambda d: d.attachment_id and d.attachment_id.datas)
        if not docs:
            raise exceptions.UserError(_("El estudiante %s no tiene archivos adjuntos disponibles para descargar en su expediente.") % self.partner_id.name)
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/student_documents/download_dossier?partner_ids={self.partner_id.id}',
            'target': 'self',
        }

    def action_download_selected_dossiers(self):
        """Acción masiva para descargar el ZIP de los documentos seleccionados."""
        if not self:
            raise exceptions.UserError(_("No hay registros seleccionados para descargar."))
        valid_docs = self.filtered(lambda d: d.attachment_id and d.attachment_id.datas)
        if not valid_docs:
            raise exceptions.UserError(_("Los documentos seleccionados no contienen archivos adjuntos disponibles para descargar en este momento."))
        doc_ids_str = ','.join(str(d.id) for d in valid_docs)
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/student_documents/download_dossier?doc_ids={doc_ids_str}',
            'target': 'self',
        }
