# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError


class CenipaSchoolVisit(models.Model):
    _name = 'cenipa.school.visit'
    _description = 'Visita Temática a Grado Escolar'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'grade_id asc, sequence asc, id asc'

    grade_id = fields.Many2one(
        'cenipa.school.grade',
        string='Grado / Sección',
        required=True,
        ondelete='cascade',
        index=True,
    )
    school_id = fields.Many2one(
        'cenipa.school',
        related='grade_id.school_id',
        string='Escuela',
        store=True,
        index=True,
    )
    topic_id = fields.Many2one(
        'cenipa.school.thematic.topic',
        string='Tema',
        ondelete='set null',
    )
    sequence = fields.Integer(string='Secuencia', default=10)
    name = fields.Char(string='Tema de la Visita', required=True)
    state = fields.Selection([
        ('pending', 'Pendiente'),
        ('done', 'Realizada'),
    ], string='Estado', default='pending', required=True, tracking=True)

    scheduled_date = fields.Date(string='Fecha Programada', tracking=True)
    execution_date = fields.Date(string='Fecha de Ejecución', readonly=True, tracking=True)
    facilitator_id = fields.Many2one(
        'res.users',
        string='Confirmada por',
        readonly=True,
    )
    observations = fields.Text(string='Observaciones')
    evidence_ids = fields.One2many(
        'cenipa.school.visit.evidence',
        'visit_id',
        string='Evidencias Fotográficas',
    )

    def action_open_confirm_wizard(self):
        """Abre el asistente para confirmar la visita ejecutada, cargar evidencia y programar la siguiente."""
        self.ensure_one()
        if self.state != 'pending':
            raise UserError(_('Esta visita ya fue confirmada como realizada.'))

        next_pending = self.grade_id.visit_ids.filtered(
            lambda v: v.state == 'pending' and v.id != self.id
        ).sorted(key=lambda v: (v.sequence, v.id))[:1]

        return {
            'name': _('Confirmar Visita: %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'cenipa.school.visit.confirm.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_visit_id': self.id,
                'default_next_visit_id': next_pending.id if next_pending else False,
                'default_execution_date': fields.Date.context_today(self),
            },
        }


class CenipaSchoolVisitEvidence(models.Model):
    _name = 'cenipa.school.visit.evidence'
    _description = 'Evidencia Fotográfica de Visita Escolar'
    _order = 'id asc'

    visit_id = fields.Many2one(
        'cenipa.school.visit',
        string='Visita',
        required=True,
        ondelete='cascade',
    )
    name = fields.Char(string='Descripción', default='Evidencia fotográfica')
    image = fields.Image(
        string='Fotografía',
        max_width=1920,
        max_height=1920,
        required=True,
    )
