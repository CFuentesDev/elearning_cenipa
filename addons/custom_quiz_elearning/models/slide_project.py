import base64
import os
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

    @api.model
    def get_cintillo_base64(self):
        img_path = os.path.join(os.path.dirname(__file__), '../static/src/img/cintillo_mppesca_cenipa.png')
        if os.path.exists(img_path):
            with open(img_path, 'rb') as f:
                return base64.b64encode(f.read()).decode('utf-8')
        return ''

    name = fields.Char(string='Nombre del Proyecto', required=True)
    description = fields.Text(string='Descripción detallada de la situación o realidad actual')
    channel_id = fields.Many2one('slide.channel', string='Curso', required=True)
    
    # --- Ficha Básica - Parte 1 ---
    start_date = fields.Date(string='Fecha de inicio del proyecto')
    funding_source = fields.Selection([
        ('publico', 'Público'),
        ('privado', 'Privado'),
        ('comunal', 'Comunal'),
        ('mixto', 'Mixto')
    ], string='Fuentes de Financiamiento')
    currency_id = fields.Many2one(
        'res.currency', 
        string='Moneda', 
        default=lambda self: self.env.ref('base.USD', raise_if_not_found=False) or self.env.company.currency_id
    )

    def _default_exchange_rate(self):
        return self.env['cenipa.exchange.rate'].get_rate_for_date()

    total_amount_current_year = fields.Monetary(string='Monto total ($ USD)', currency_field='currency_id')
    exchange_rate = fields.Float(
        string='Tasa de Cambio (Bs/USD)', 
        digits=(12, 4), 
        default=_default_exchange_rate,
        compute='_compute_exchange_rate', 
        store=True, 
        readonly=False,
        help="Tasa oficial aplicada para convertir el costo a Bolívares (VES)."
    )
    ves_currency_id = fields.Many2one(
        'res.currency', 
        string='Moneda Bs.', 
        compute='_compute_ves_currency'
    )
    total_amount_ves = fields.Monetary(
        string='Monto total en Bolívares (Bs.)', 
        currency_field='ves_currency_id', 
        compute='_compute_total_amount_ves', 
        store=True
    )
    
    coordinator_id = fields.Many2one('res.partner', string='Responsable Tutor')
    coordinator_vat = fields.Char(related='coordinator_id.vat', string='Cédula', readonly=True)
    coordinator_email = fields.Char(related='coordinator_id.email', string='Correo electrónico', readonly=True)
    coordinator_phone = fields.Char(related='coordinator_id.phone', string='Teléfono', readonly=True)

    # --- Plan de la Patria (7T) ---
    transformation_id = fields.Many2one('cenipa.plan.transformation', string='Transformación')
    historic_alignment_axis_id = fields.Many2one('cenipa.plan.historic_axis', string='Eje de Alineación Histórica', domain="[('transformation_id', '=', transformation_id)]")
    strategic_impulse_line_id = fields.Many2one('cenipa.plan.strategic_line', string='Línea de Impulso Estratégica', domain="[('historic_axis_id', '=', historic_alignment_axis_id)]")
    action_focus_id = fields.Many2one('cenipa.plan.action_focus', string='Foco de Acción', domain="[('strategic_line_id', '=', strategic_impulse_line_id)]")

    # --- Localización del Proyecto ---
    state_id = fields.Many2one('res.country.state', string='Estado', domain="[('country_id.code', '=', 'VE')]")
    municipality_id = fields.Many2one('res.country.municipality', string='Municipio', domain="[('state_id', '=', state_id)]")
    parish_id = fields.Many2one('res.country.parish', string='Parroquia', domain="[('municipality_id', '=', municipality_id)]")
    
    # --- Localización Comunal ---
    commune_code = fields.Char(string='Código de la Comuna')
    commune_name = fields.Char(string='Nombre de la Comuna')
    commune_location = fields.Text(string='Dirección Exacta (ej. Calle Principal, Sector El Sol)')
    
    tutor_ids = fields.Many2many(
        'res.users',
        'slide_project_tutor_rel',
        'project_id',
        'user_id',
        string='Tutores Asignados',
        domain="[('is_tutor', '=', True), ('tutor_state_ids', '=', state_id)]"
    )

    # --- Motor de Formularios (Form Builder) ---
    phase_id = fields.Many2one('slide.project.phase', string='Fase Actual')
    form_template_id = fields.Many2one('slide.project.form.template', string='Plantilla de Proyecto', ondelete='set null')
    
    form_value_ids = fields.One2many('slide.project.form.value', 'project_id', string='Respuestas del Formulario')
    composite_row_ids = fields.One2many('slide.project.form.composite.row', 'project_id', string='Filas de Tablas Compuestas')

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

    def _compute_ves_currency(self):
        ves = self.env.ref('base.VES', raise_if_not_found=False)
        if not ves:
            ves = self.env['res.currency'].search([('name', '=', 'VES')], limit=1)
        for rec in self:
            rec.ves_currency_id = ves or self.env.company.currency_id

    @api.depends('start_date')
    def _compute_exchange_rate(self):
        latest_rate = self.env['cenipa.exchange.rate'].get_rate_for_date()
        for rec in self:
            if not rec.exchange_rate or rec.exchange_rate <= 1.0 or rec.exchange_rate > 100000.0:
                target_date = rec.start_date or fields.Date.context_today(rec)
                rec.exchange_rate = self.env['cenipa.exchange.rate'].get_rate_for_date(target_date) or latest_rate

    def action_update_exchange_rate(self):
        latest_rate = self.env['cenipa.exchange.rate'].get_rate_for_date()
        for rec in self:
            rec.write({'exchange_rate': latest_rate})

    @api.depends('total_amount_current_year', 'exchange_rate')
    def _compute_total_amount_ves(self):
        for rec in self:
            rate = rec.exchange_rate or 1.0
            rec.total_amount_ves = (rec.total_amount_current_year or 0.0) * rate

    def _auto_init(self):
        res = super()._auto_init()
        try:
            self._cr.execute("UPDATE res_currency SET active = true WHERE name IN ('USD', 'VES');")
            usd = self.env.ref('base.USD', raise_if_not_found=False)
            if usd:
                self._cr.execute("UPDATE slide_project SET currency_id = %s WHERE currency_id IS NULL;", (usd.id,))
            latest_rate = self.env['cenipa.exchange.rate'].get_rate_for_date()
            if latest_rate and latest_rate > 1.0:
                self._cr.execute("""
                    UPDATE slide_project 
                    SET exchange_rate = %s,
                        total_amount_ves = COALESCE(total_amount_current_year, 0.0) * %s
                    WHERE exchange_rate IS NULL OR exchange_rate <= 1.0 OR exchange_rate > 100000.0;
                """, (latest_rate, latest_rate))
        except Exception:
            pass
        return res

    @api.constrains('participant_ids')
    def _check_participants_unique_project(self):
        for project in self:
            for participant in project.participant_ids:
                other_projects = participant.project_ids.filtered(lambda p: p.id != project.id)
                if other_projects:
                    raise ValidationError(f"No permitido: {participant.partner_id.name} ya pertenece al proyecto '{other_projects[0].name}'. Un participante no puede estar en más de un proyecto simultáneamente.")

    @api.model
    def create(self, vals):
        if 'channel_id' in vals:
            channel = self.env['slide.channel'].browse(vals['channel_id'])
            template = channel.project_template_id.exists() or self.env['slide.project.form.template'].search([], limit=1)
            if template:
                if 'form_template_id' not in vals:
                    vals['form_template_id'] = template.id
                if 'phase_id' not in vals and template.phase_ids:
                    first_phase = template.phase_ids.sorted(key=lambda p: p.sequence)[0]
                    vals['phase_id'] = first_phase.id

        if 'exchange_rate' not in vals or not vals.get('exchange_rate') or vals.get('exchange_rate') <= 1.0 or vals.get('exchange_rate') > 100000.0:
            target_date = vals.get('start_date') or fields.Date.context_today(self)
            vals['exchange_rate'] = self.env['cenipa.exchange.rate'].get_rate_for_date(target_date) or self.env['cenipa.exchange.rate'].get_rate_for_date()

        project = super(SlideProject, self).create(vals)
        
        if project.leader_id:
            project.leader_id.project_state = 'confirmed'
            
        miembros = project.participant_ids.filtered(lambda p: p.id != project.leader_id.id)
        if miembros:
            miembros.write({'project_state': 'pending'})
            
        return project


    def write(self, vals):
        if 'exchange_rate' in vals:
            rate = vals.get('exchange_rate')
            if not rate or rate <= 1.0 or rate > 100000.0:
                target_date = vals.get('start_date') or (self[:1].start_date if self else None) or fields.Date.context_today(self)
                vals['exchange_rate'] = self.env['cenipa.exchange.rate'].get_rate_for_date(target_date) or self.env['cenipa.exchange.rate'].get_rate_for_date()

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
    project_template_id = fields.Many2one(
        'slide.project.form.template',
        string='Plantilla del Proyecto',
        compute='_compute_project_template_id',
        store=False,
        readonly=True
    )

    @api.depends('project_id.form_template_id', 'project_id.channel_id.project_template_id')
    def _compute_project_template_id(self):
        for rec in self:
            rec.project_template_id = (
                rec.project_id.form_template_id.exists() or 
                (rec.project_id.channel_id and rec.project_id.channel_id.project_template_id.exists())
            )

    phase_id = fields.Many2one(
        'slide.project.phase', 
        string='Fase del Proyecto',
        domain="[('template_id', '=', project_template_id)]",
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
        # ('rejected', 'Reprobado')
    ], string='Estado de Corrección', default='delivered')
    
    observations = fields.Html(string='Observaciones')
    
    form_value_ids = fields.Many2many(
        'slide.project.form.value', 
        'deliverable_form_value_rel', 
        'deliverable_id', 'value_id',
        compute='_compute_filtered_values', 
        store=True,
        readonly=False, 
        string='Respuestas Simples'
    )
    composite_row_ids = fields.Many2many(
        'slide.project.form.composite.row', 
        'deliverable_composite_row_rel', 
        'deliverable_id', 'row_id',
        compute='_compute_filtered_values', 
        store=True,
        readonly=False, 
        string='Filas de Tablas'
    )
    
    @api.depends('project_id', 'phase_id', 'project_id.form_value_ids', 'project_id.composite_row_ids', 'project_id.form_value_ids.field_id.phase_id', 'project_id.composite_row_ids.field_id.phase_id')
    def _compute_filtered_values(self):
        for rec in self:
            if rec.project_id and rec.phase_id:
                template = rec.project_id.form_template_id.exists() or (rec.project_id.channel_id and rec.project_id.channel_id.project_template_id.exists())
                if template:
                    phase_fields = self.env['slide.project.form.field'].sudo().search([
                        ('template_id', '=', template.id),
                        ('phase_id', '=', rec.phase_id.id),
                        ('field_type', '!=', 'composite')
                    ])
                    existing_field_ids = rec.project_id.form_value_ids.mapped('field_id.id')
                    for f in phase_fields:
                        if f.id not in existing_field_ids:
                            self.env['slide.project.form.value'].sudo().create({
                                'project_id': rec.project_id.id,
                                'field_id': f.id,
                                'value_char': "",
                                'value_text': "",
                                'value_integer': 0,
                                'value_float': 0.0,
                                'value_selection_id': False
                            })
                values = rec.project_id.form_value_ids.filtered(lambda v: not v.field_id.phase_id or v.field_id.phase_id.id == rec.phase_id.id)
                rows = rec.project_id.composite_row_ids.filtered(lambda r: not r.field_id.phase_id or r.field_id.phase_id.id == rec.phase_id.id)
                rec.form_value_ids = [(6, 0, values.ids)]
                rec.composite_row_ids = [(6, 0, rows.ids)]
            else:
                rec.form_value_ids = [(5, 0, 0)]
                rec.composite_row_ids = [(5, 0, 0)]
    
    tutor_id = fields.Many2one(
        'res.users', 
        string='Tutor Evaluador',
        domain="[('is_tutor', '=', True)]",
        readonly=True 
    )

    @api.onchange('form_value_ids', 'composite_row_ids')
    def _onchange_evaluation_fields(self):
        for rec in self:
            vals = rec.form_value_ids
            rows = rec.composite_row_ids
            
            if not vals and not rows:
                continue
                
            all_approved = True
            any_interaction = False
            
            for v in vals:
                if not v.is_approved:
                    all_approved = False
                if v.is_approved or v.tutor_comment:
                    any_interaction = True
                    
            for r in rows:
                if not r.is_approved:
                    all_approved = False
                if r.is_approved or r.tutor_comment:
                    any_interaction = True
                    
            if all_approved:
                rec.state = 'approved'
            elif any_interaction:
                rec.state = 'needs_modification'

    def write(self, vals):
        campos_correccion = ['state', 'observations', 'corrected_file_data', 'corrected_file_name']
        is_tutor_action = any(campo in vals for campo in campos_correccion)
        
        if is_tutor_action:
            vals['tutor_id'] = self.env.user.id
                
        res = super(SlideProjectDeliverable, self).write(vals)
        
        if is_tutor_action:
            for record in self:
                if record.state in ['needs_modification', 'approved']:
                    missing_comments = False
                    for v in record.form_value_ids:
                        if not v.is_approved and not v.tutor_comment:
                            missing_comments = True
                            break
                    if not missing_comments:
                        for r in record.composite_row_ids:
                            if not r.is_approved and not r.tutor_comment:
                                missing_comments = True
                                break
                    if missing_comments:
                        raise ValidationError('Para calificar el entregable, es obligatorio colocar un "Comentario" en todas las líneas o tablas que NO estén marcadas como "Aprobadas".')
        
        if 'state' in vals and vals['state'] == 'approved':
            for record in self:
                project_sudo = record.project_id.sudo()
                template = project_sudo.form_template_id.exists() or (project_sudo.channel_id and project_sudo.channel_id.project_template_id.exists())
                if project_sudo and record.phase_id and template:
                    phases = template.phase_ids.sorted(key=lambda p: p.sequence)
                    for i, phase in enumerate(phases):
                        if phase.id == record.phase_id.id and i + 1 < len(phases):
                            next_phase = phases[i + 1]
                            project_sudo.write({'phase_id': next_phase.id})
                            break
                            
        return res