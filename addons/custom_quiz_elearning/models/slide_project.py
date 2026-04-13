from odoo import api, fields, models
from odoo.exceptions import ValidationError

class SlideChannelPartner(models.Model):
    _inherit = 'slide.channel.partner'

    project_ids = fields.Many2many(
        comodel_name='slide.project', 
        relation='slide_project_channel_partner_rel', 
        column1='channel_partner_id', 
        column2='project_id', 
        string='Proyectos de Curso'
    )

    project_id = fields.Many2one(
        comodel_name='slide.project', 
        string='Proyecto Actual',
        compute='_compute_project_id',
        store=False
    )

    project_state = fields.Selection([
        ('pending', 'Invitación Pendiente'),
        ('confirmed', 'Confirmado')
    ], string='Estado en Proyecto', default='pending')

    @api.depends('project_ids')
    def _compute_project_id(self):
        for record in self:
            if record.project_ids:
                record.project_id = record.project_ids[0].id
            else:
                record.project_id = False
    


class SlideProject(models.Model):
    _name = 'slide.project'
    _description = 'Proyecto de Curso'

    name = fields.Char(string='Nombre del Proyecto', required=True)
    description = fields.Text(string='Descripción del Proyecto')
    channel_id = fields.Many2one('slide.channel', string='Curso', required=True)
    
    leader_id = fields.Many2one(
        'slide.channel.partner', 
        string='Líder del Proyecto',
        domain="[('channel_id', '=', channel_id)]" 
    )
    
    leader_state_id = fields.Many2one(
        'res.country.state',
        string='Estado', 
        related='leader_id.partner_state_id', 
        readonly=True
    )
    
    participant_ids = fields.Many2many(
        comodel_name='slide.channel.partner', 
        relation='slide_project_channel_partner_rel',
        column1='project_id',                         
        column2='channel_partner_id',                 
        string='Participantes',
        domain="[('channel_id', '=', channel_id)]"
    )

    deliverable_ids = fields.One2many(
        'slide.project.deliverable', 
        'project_id', 
        string='Entregables'
    )

    @api.constrains('participant_ids')
    def _check_participants_unique_project(self):
        for project in self:
            for participant in project.participant_ids:
                other_projects = participant.project_ids.filtered(lambda p: p.id != project.id)
                if other_projects:
                    raise ValidationError(f"No permitido: {participant.partner_id.name} ya pertenece al proyecto '{other_projects[0].name}'. Un participante no puede estar en más de un proyecto simultáneamente.")

    @api.model
    def create(self, vals):
        project = super(SlideProject, self).create(vals)
        
        if project.leader_id:
            project.leader_id.project_state = 'confirmed'
            
        miembros = project.participant_ids.filtered(lambda p: p.id != project.leader_id.id)
        if miembros:
            miembros.write({'project_state': 'pending'})
            
        return project

    def write(self, vals):
        participantes_previos = {p.id: p.participant_ids.ids for p in self}
        
        res = super(SlideProject, self).write(vals)
        
        if 'participant_ids' in vals or 'leader_id' in vals:
            for project in self:
                viejos_ids = participantes_previos.get(project.id, [])
                
                # A. Detectar nuevos miembros que entraron en esta edición
                nuevos_miembros = project.participant_ids.filtered(lambda p: p.id not in viejos_ids and p.id != project.leader_id.id)
                if nuevos_miembros:
                    nuevos_miembros.write({'project_state': 'pending'})
                    
                # B. Detectar miembros que fueron ELIMINADOS del proyecto y resetearlos a cero
                salieron_ids = [v for v in viejos_ids if v not in project.participant_ids.ids]
                if salieron_ids:
                    salieron = self.env['slide.channel.partner'].browse(salieron_ids)
                    salieron.write({'project_state': 'pending'}) 
                    
                # C. Proteger siempre el estado del líder
                if project.leader_id and project.leader_id.project_state != 'confirmed':
                    project.leader_id.write({'project_state': 'confirmed'})
                    
        return res


class SlideProjectDeliverable(models.Model):
    _name = 'slide.project.deliverable'
    _description = 'Entregable del Proyecto'

    project_id = fields.Many2one('slide.project', string='Proyecto', ondelete='cascade')
    project_channel_id = fields.Many2one(related='project_id.channel_id')

    phase_id = fields.Many2one(
        'slide.project.phase', 
        string='Fase del Proyecto',
        domain="[('channel_id', '=', project_channel_id)]",
        required=True
    )

    author_id = fields.Many2one('res.users', string='Autor de la Carga', default=lambda self: self.env.user)
    
    file_data = fields.Binary(string='Archivo Adjunto', required=True)
    file_name = fields.Char(string='Nombre del Archivo')
    
    corrected_file_data = fields.Binary(string='Archivo Corregido')
    corrected_file_name = fields.Char(string='Nombre del Archivo Corregido')
    
    delivery_date = fields.Datetime(string='Fecha y Hora de Entrega', default=fields.Datetime.now, readonly=True)
    
    state = fields.Selection([
        ('delivered', 'Entregado'),
        ('approved', 'Aprobado'),
        ('needs_modification', 'Requiere Modificación'),
        ('rejected', 'Reprobado')
    ], string='Estado de Corrección', default='delivered')
    
    observations = fields.Html(string='Observaciones')
    
    tutor_id = fields.Many2one(
        'res.users', 
        string='Tutor Evaluador',
        domain="[('is_tutor', '=', True)]",
        readonly=True 
    )

    def write(self, vals):
        campos_correccion = ['state', 'observations', 'corrected_file_data', 'corrected_file_name']
        
        if any(campo in vals for campo in campos_correccion):
            vals['tutor_id'] = self.env.user.id
                
        return super(SlideProjectDeliverable, self).write(vals)