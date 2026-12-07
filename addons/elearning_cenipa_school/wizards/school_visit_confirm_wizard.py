# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class CenipaSchoolVisitConfirmWizard(models.TransientModel):
    _name = 'cenipa.school.visit.confirm.wizard'
    _description = 'Confirmar Visita Escolar'

    visit_id = fields.Many2one('cenipa.school.visit', string='Visita a Confirmar', required=True, readonly=True)
    next_visit_id = fields.Many2one('cenipa.school.visit', string='Siguiente Visita Pendiente', readonly=True)
    has_next_visit = fields.Boolean(compute='_compute_has_next_visit')

    execution_date = fields.Date(
        string='Fecha de Ejecución',
        required=True,
        default=fields.Date.context_today,
    )
    observations = fields.Text(string='Observaciones', required=True)
    evidence_image = fields.Image(
        string='Evidencia Fotográfica',
        max_width=1920,
        max_height=1920,
    )
    evidence_description = fields.Char(
        string='Descripción de Evidencia',
        default='Evidencia fotográfica de la visita',
    )
    additional_attachment_ids = fields.Many2many(
        'ir.attachment',
        string='Evidencias Fotográficas Adicionales',
    )
    next_visit_date = fields.Date(string='Fecha de Próxima Visita')

    @api.depends('next_visit_id')
    def _compute_has_next_visit(self):
        for wiz in self:
            wiz.has_next_visit = bool(wiz.next_visit_id)

    def action_confirm_visit(self):
        """Confirma la visita realizada, guarda evidencia y asigna fecha a la próxima visita."""
        self.ensure_one()
        visit = self.visit_id
        if visit.state != 'pending':
            raise ValidationError(_('La visita seleccionada ya fue confirmada.'))

        if not self.evidence_image and not self.additional_attachment_ids:
            raise ValidationError(_('Debe cargar al menos una evidencia fotográfica de la visita realizada.'))

        if self.next_visit_id and not self.next_visit_date:
            raise ValidationError(_('Debe indicar la fecha de la próxima visita pendiente.'))

        if self.next_visit_date and self.execution_date and self.next_visit_date < self.execution_date:
            raise ValidationError(_('La fecha de la próxima visita no puede ser anterior a la fecha de ejecución.'))

        Evidence = self.env['cenipa.school.visit.evidence']
        if self.evidence_image:
            Evidence.create({
                'visit_id': visit.id,
                'name': self.evidence_description or _('Evidencia fotográfica'),
                'image': self.evidence_image,
            })
        for att in self.additional_attachment_ids:
            if att.datas:
                Evidence.create({
                    'visit_id': visit.id,
                    'name': att.name or _('Evidencia adicional'),
                    'image': att.datas,
                })

        visit.write({
            'state': 'done',
            'execution_date': self.execution_date,
            'observations': self.observations,
            'facilitator_id': self.env.user.id,
        })

        if self.next_visit_id and self.next_visit_date:
            self.next_visit_id.write({'scheduled_date': self.next_visit_date})

        return {'type': 'ir.actions.act_window_close'}
