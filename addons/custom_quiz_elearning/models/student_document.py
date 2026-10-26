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


class CenipaStudentDocumentRejectionReason(models.Model):
    _name = 'cenipa.student.document.rejection.reason'
    _description = 'Motivo de Rechazo de Documento Estudiantil CENIPA'
    _order = 'sequence, name'

    name = fields.Char(string='Motivo de Rechazo', required=True, translate=True)
    code = fields.Char(string='Código', index=True)
    sequence = fields.Integer(string='Secuencia', default=10)
    description = fields.Text(
        string='Explicación / Instrucción Sugerida para el Estudiante',
        required=True,
        translate=True,
        help='Texto predeterminado que se mostrará al estudiante para orientar la corrección del documento.'
    )
    document_type_ids = fields.Many2many(
        'cenipa.student.document.type',
        'cenipa_student_doc_reject_reason_type_rel',
        'reason_id',
        'doc_type_id',
        string='Aplica a Tipos de Documento',
        help='Dejar vacío si este motivo aplica a todos los tipos de documento.'
    )
    active = fields.Boolean(string='Activo', default=True)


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
    
    rejection_reason_id = fields.Many2one(
        'cenipa.student.document.rejection.reason',
        string='Motivo de Rechazo Catalogado',
        tracking=True,
        ondelete='set null'
    )
    rejection_reason = fields.Text(string='Motivo de Rechazo / Observación', tracking=True)
    reviewed_by = fields.Many2one('res.users', string='Revisado por', readonly=True)
    review_date = fields.Datetime(string='Fecha de Revisión', readonly=True)

    @api.onchange('rejection_reason_id')
    def _onchange_rejection_reason_id(self):
        for rec in self:
            if rec.rejection_reason_id:
                rec.rejection_reason = rec.rejection_reason_id.description or rec.rejection_reason_id.name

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
                'rejection_reason': False,
                'rejection_reason_id': False,
            })
            rec.message_post(
                body=_("✅ Documento <b>%s</b> aprobado exitosamente por %s.") % (rec.document_type_id.name, self.env.user.name),
                subtype_xmlid="mail.mt_note"
            )

    def action_open_reject_wizard(self):
        """Abre el modal para seleccionar o escribir el motivo de rechazo del documento."""
        if not self:
            raise exceptions.UserError(_("No hay documentos seleccionados para rechazar."))
        ctx = dict(self.env.context or {})
        ctx.update({
            'default_document_ids': [(6, 0, self.ids)],
            'active_ids': self.ids,
            'active_id': self.ids[0] if len(self) == 1 else False,
            'active_model': self._name,
        })
        if len(self) == 1:
            if self.rejection_reason_id:
                ctx['default_rejection_reason_id'] = self.rejection_reason_id.id
            if self.rejection_reason:
                ctx['default_rejection_reason'] = self.rejection_reason
        return {
            'name': _('Rechazar Documento Estudiantil'),
            'type': 'ir.actions.act_window',
            'res_model': 'cenipa.student.document.reject.wizard',
            'view_mode': 'form',
            'view_id': self.env.ref('custom_quiz_elearning.view_cenipa_student_document_reject_wizard_form').id,
            'target': 'new',
            'context': ctx,
        }

    def action_reject(self, reason=None, rejection_reason_id=False):
        """
        Si se invoca desde la interfaz gráfica sin argumento `reason` (y sin `skip_reject_wizard`),
        abre el asistente modal para que el revisor indique el motivo de rechazo.
        Si se invoca con `reason` o desde la confirmación del modal (`skip_reject_wizard=True`),
        aplica el rechazo validando que exista el motivo.
        """
        if reason is None and not self.env.context.get('skip_reject_wizard'):
            return self.action_open_reject_wizard()

        for rec in self:
            reason_record = (
                self.env['cenipa.student.document.rejection.reason'].browse(rejection_reason_id)
                if rejection_reason_id else rec.rejection_reason_id
            )
            motivo = (
                reason
                or rec.rejection_reason
                or (reason_record and (reason_record.description or reason_record.name))
                or ''
            ).strip()
            if not motivo:
                raise exceptions.UserError(_("Por favor especifique el motivo del rechazo para que el estudiante pueda corregir el documento."))
            vals = {
                'state': 'rejected',
                'rejection_reason': motivo,
                'reviewed_by': self.env.user.id,
                'review_date': fields.Datetime.now(),
            }
            if rejection_reason_id:
                vals['rejection_reason_id'] = rejection_reason_id
            rec.write(vals)
            reason_label = f" ({reason_record.name})" if reason_record else ""
            rec.message_post(
                body=_("❌ Documento <b>%s</b> rechazado%s. Motivo: %s") % (rec.document_type_id.name, reason_label, motivo),
                subtype_xmlid="mail.mt_note"
            )
        return True

    def action_reset_pending(self):
        for rec in self:
            rec.write({
                'state': 'pending',
                'rejection_reason': False,
                'rejection_reason_id': False,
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
        partner_docs = getattr(self.partner_id, 'cenipa_student_document_ids', self.env['cenipa.student.document'])
        docs = partner_docs.filtered(lambda d: d.attachment_id and d.attachment_id.datas)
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


class CenipaStudentDocumentRejectWizard(models.TransientModel):
    _name = 'cenipa.student.document.reject.wizard'
    _description = 'Asistente para Rechazar Documento Estudiantil'

    document_ids = fields.Many2many(
        'cenipa.student.document',
        'cenipa_student_doc_reject_wiz_rel',
        'wizard_id',
        'document_id',
        string='Documentos a Rechazar',
        required=True
    )
    document_id = fields.Many2one(
        'cenipa.student.document',
        string='Documento',
        compute='_compute_single_document'
    )
    is_multi = fields.Boolean(
        string='Rechazo Múltiple',
        compute='_compute_single_document'
    )
    partner_id = fields.Many2one(
        'res.partner',
        string='Estudiante / Participante',
        related='document_id.partner_id',
        readonly=True
    )
    document_type_id = fields.Many2one(
        'cenipa.student.document.type',
        string='Tipo de Documento',
        related='document_id.document_type_id',
        readonly=True
    )
    rejection_reason_id = fields.Many2one(
        'cenipa.student.document.rejection.reason',
        string='Motivo de Rechazo Frecuente',
        domain="['|', ('document_type_ids', '=', False), ('document_type_ids', 'in', [document_type_id])]",
        help='Seleccione un motivo estandarizado o cree uno nuevo. Al seleccionarlo se autocompletará la explicación.'
    )
    rejection_reason = fields.Text(
        string='Explicación / Motivo de Rechazo para el Estudiante',
        required=True,
        help='Indique con claridad qué debe corregir el estudiante al volver a cargar su documento.'
    )

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        active_ids = self.env.context.get('active_ids') or []
        if not res.get('document_ids') and active_ids and self.env.context.get('active_model') == 'cenipa.student.document':
            res['document_ids'] = [(6, 0, active_ids)]
            if len(active_ids) == 1:
                doc = self.env['cenipa.student.document'].browse(active_ids[0])
                if doc.exists():
                    if not res.get('rejection_reason_id') and doc.rejection_reason_id:
                        res['rejection_reason_id'] = doc.rejection_reason_id.id
                    if not res.get('rejection_reason') and doc.rejection_reason:
                        res['rejection_reason'] = doc.rejection_reason
        return res

    @api.depends('document_ids')
    def _compute_single_document(self):
        for wiz in self:
            wiz.is_multi = len(wiz.document_ids) > 1
            wiz.document_id = wiz.document_ids[0] if len(wiz.document_ids) == 1 else False

    @api.onchange('rejection_reason_id')
    def _onchange_rejection_reason_id(self):
        for wiz in self:
            if wiz.rejection_reason_id:
                wiz.rejection_reason = wiz.rejection_reason_id.description or wiz.rejection_reason_id.name

    def action_confirm_reject(self):
        self.ensure_one()
        if not self.document_ids:
            raise exceptions.UserError(_("No hay documentos asociados para rechazar."))
        motivo = (
            self.rejection_reason
            or (self.rejection_reason_id and (self.rejection_reason_id.description or self.rejection_reason_id.name))
            or ''
        ).strip()
        if not motivo:
            raise exceptions.UserError(_("Por favor especifique el motivo del rechazo para que el estudiante pueda corregir el documento."))

        self.document_ids.with_context(skip_reject_wizard=True).action_reject(
            reason=motivo,
            rejection_reason_id=self.rejection_reason_id.id if self.rejection_reason_id else False
        )
        return {'type': 'ir.actions.act_window_close'}

