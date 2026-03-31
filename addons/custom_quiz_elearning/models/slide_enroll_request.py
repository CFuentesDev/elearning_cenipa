from odoo import api, fields, models

class SlideEnrollRequest(models.Model):
    _name = 'slide.enroll.request'
    _description = 'Solicitud de Inscripción a Curso'
    _order = 'create_date desc'

    name = fields.Char(string='Referencia', required=True, copy=False, readonly=True, default='Nuevo')
    channel_id = fields.Many2one('slide.channel', string='Curso', required=True, ondelete='cascade')
    user_id = fields.Many2one('res.users', string='Solicitante', default=lambda self: self.env.user, required=True)
    request_date = fields.Datetime(string='Fecha de solicitud', default=fields.Datetime.now, required=True)
    state = fields.Selection([
        ('draft', 'Borrador'),
        ('approved', 'Aprobado'),
        ('rejected', 'Rechazado')
    ], string='Estado', default='draft', required=True)

    @api.model
    def create(self, vals):
        if vals.get('name', 'Nuevo') == 'Nuevo':
            vals['name'] = self.env['ir.sequence'].next_by_code('slide.enroll.request') or 'Nuevo'
        return super(SlideEnrollRequest, self).create(vals)
    
    def action_approve(self):
        for req in self:
            if req.state == 'draft':
                req.channel_id.sudo()._action_add_members(req.user_id.partner_id)
                req.state = 'approved'

    def action_reject(self):
        for req in self:
            if req.state == 'draft':
                req.state = 'rejected'