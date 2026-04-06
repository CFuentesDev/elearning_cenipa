from odoo import api, fields, models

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
        'slide.channel.partner', 
        string='Participantes',
        domain="[('channel_id', '=', channel_id)]"
    )

    deliverable_ids = fields.One2many(
        'slide.project.deliverable', 
        'project_id', 
        string='Entregables'
    )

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
        domain="[('is_tutor', '=', True)]"
    )