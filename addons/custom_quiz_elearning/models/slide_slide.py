# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import AccessError

def _slide_sort_key(slide):
    """Clave de ordenamiento segura para slide.slide que soporta NewId y números enteros.

    Criterios de orden:
    1. Secuencia (entero, default 0 si es None/False).
    2. Encabezado de sección primero (0 para is_category=True, 1 para contenidos regulares),
       garantizando que la sección preceda a sus lecciones hijas si comparten secuencia.
    3. Identificador de registro:
       - Registros persistidos en BD: (0, slide.id) ordenados numéricamente.
       - Registros en memoria (NewId sin persistir): (1, 0), apoyándose en la estabilidad
         de Timsort para mantener el orden de inserción sin comparar NewId entre sí.
    """
    seq = slide.sequence if slide.sequence is not None else 0
    cat_order = 0 if slide.is_category else 1
    if isinstance(slide.id, int):
        rec_id = (0, slide.id)
    elif getattr(slide, '_origin', None) and isinstance(slide._origin.id, int):
        rec_id = (0, slide._origin.id)
    else:
        rec_id = (1, 0)
    return (seq, cat_order, rec_id)


class SlideChannel(models.Model):
    _inherit = 'slide.channel'

    restrict_sequence = fields.Boolean(
            string="Forzar Prelación",
            help="No se podrá acceder al contenido B sin haber finalizado el A."
        )

    project_phase_ids = fields.Many2many(
        'slide.project.phase',
        string="Fases del Proyecto Dummy"
    )

    custom_has_pending_request = fields.Boolean(
        string="Tiene solicitud pendiente",
        compute="_compute_custom_has_pending_request"
    )



    project_template_id = fields.Many2one(
        'slide.project.form.template',
        string='Plantilla de Formulario Dinámico',
        ondelete='set null',
        help='Plantilla de campos dinámicos que se usará cuando los participantes creen un proyecto en este curso.'
    )

    continuous_delivery_mode = fields.Boolean(
        string="Habilitar Entrega Continua de Fases",
        default=True,
        help="Permite a los participantes cargar y entregar todas las fases del proyecto sin esperar la aprobación previa del tutor entre fases."
    )

    academic_hours = fields.Integer(
        string="Horas Académicas",
        default=0,
        help="Cantidad de horas académicas asignadas a este curso."
    )
    student_document_count = fields.Integer(
        string="Expedientes de Participantes",
        compute="_compute_student_document_count"
    )

    def _compute_student_document_count(self):
        for channel in self:
            partner_ids = channel.channel_partner_ids.mapped('partner_id').ids
            if partner_ids:
                channel.student_document_count = self.env['cenipa.student.document'].search_count([
                    ('partner_id', 'in', partner_ids)
                ])
            else:
                channel.student_document_count = 0

    def action_view_student_dossiers(self):
        self.ensure_one()
        partner_ids = self.channel_partner_ids.mapped('partner_id').ids
        return {
            'name': _('Expedientes: %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'cenipa.student.document',
            'view_mode': 'tree,form',
            'domain': [('partner_id', 'in', partner_ids)],
            'context': {
                'default_channel_id': self.id,
                'search_default_group_by_partner_state_id': 1,
                'search_default_group_by_partner': 1,
            }
        }

    def action_download_channel_dossiers(self):
        self.ensure_one()
        partner_ids = self.channel_partner_ids.mapped('partner_id').ids
        docs = self.env['cenipa.student.document'].search([
            ('partner_id', 'in', partner_ids),
            ('attachment_id', '!=', False)
        ]).filtered(lambda d: d.attachment_id and d.attachment_id.datas)
        if not docs:
            raise exceptions.UserError(_("El curso '%s' no tiene documentos con archivos disponibles para descargar.") % self.name)
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/student_documents/download_dossier?channel_id={self.id}',
            'target': 'self',
        }

    def _compute_custom_has_pending_request(self):
        for channel in self:
            if self.env.user == self.env.ref('base.public_user'):
                channel.custom_has_pending_request = False
            else:
                request = self.env['slide.enroll.request'].search([
                    ('channel_id', '=', channel.id),
                    ('user_id', '=', self.env.user.id),
                    ('state', 'in', ['draft', 'approved']) 
                ], limit=1)
                
                channel.custom_has_pending_request = bool(request)

    def _get_default_enroll_msg(self):
        return _('Solicitar Acceso')

    def action_fix_slide_sections(self):
        for channel in self:
            slides = sorted(channel.slide_ids, key=_slide_sort_key)
            seq = 10
            for slide in slides:
                slide.sequence = seq
                seq += 10
        self.mapped('slide_ids')._compute_category_id()

class SlideProjectPhase(models.Model):
    _name = 'slide.project.phase'
    _description = 'Fase del Proyecto'
    _order = 'sequence, id'

    sequence = fields.Integer(string='Secuencia', default=10)
    name = fields.Char(string='Nombre de la Fase', required=True)
    instruction = fields.Text(string='Instrucciones')
    instruction_file_ids = fields.Many2many(
        'ir.attachment', 
        string='Archivos de Instrucciones'
    )
    template_id = fields.Many2one('slide.project.form.template', string='Plantilla', ondelete='cascade')

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for record in records:
            if record.instruction_file_ids:
                record.instruction_file_ids.sudo().write({
                    'res_model': self._name,
                    'res_id': record.id,
                    'public': True
                })
        return records

    def write(self, vals):
        res = super().write(vals)
        if 'instruction_file_ids' in vals:
            for record in self:
                record.instruction_file_ids.sudo().write({
                    'res_model': self._name,
                    'res_id': record.id,
                    'public': True
                })
        return res


class Slide(models.Model):
    _inherit = 'slide.slide'

    @api.depends('channel_id.slide_ids.is_category', 'channel_id.slide_ids.sequence')
    def _compute_category_id(self):
        """Match section assignment to the backend content list order.

        Odoo's default tie-breaker for equal sequences differs from the
        content tab list (_order), which can leave published slides linked
        to the wrong section and show sections as (vacío) on the website.
        """
        self.category_id = False

        channel_slides = {}
        for slide in self:
            if slide.channel_id and slide.channel_id not in channel_slides:
                channel_slides[slide.channel_id] = slide.channel_id.slide_ids

        for slides in channel_slides.values():
            current_category = self.env['slide.slide']
            slide_list = sorted(slides, key=_slide_sort_key)
            for slide in slide_list:
                if slide.is_category:
                    current_category = slide
                elif slide.category_id != current_category:
                    slide.category_id = current_category.id if current_category else False

    quiz_attempt_ids = fields.One2many('slide.quiz.attempt', 'slide_id', string="Historial de Intentos")

    is_locked_by_sequence = fields.Boolean(
        string="Bloqueado por Prelación",
        compute='_compute_is_locked_by_sequence'
    )

    @api.depends('channel_id.restrict_sequence', 'channel_id.slide_ids', 'user_membership_id')
    def _compute_is_locked_by_sequence(self):
        if not self:
            return

        is_officer = self.env.user.has_group('website_slides.group_website_slides_officer')

        # 1. Obtenemos el estado de completado de todos los slides del usuario de una sola vez
        user_slides = self.env['slide.slide.partner'].sudo().search([
            ('partner_id', '=', self.env.user.partner_id.id),
            ('completed', '=', True)
        ])
        completed_slide_ids = set(user_slides.mapped('slide_id').ids)

        # 2. Agrupar y ordenar los slides por canal una sola vez fuera del bucle
        channel_slides_map = {}
        for channel in self.mapped('channel_id'):
            if channel.restrict_sequence and not is_officer:
                sorted_slides = sorted(
                    channel.slide_ids.filtered(lambda s: not s.is_category and s.is_published),
                    key=_slide_sort_key
                )
                channel_slides_map[channel.id] = [s.id for s in sorted_slides]

        for slide in self:
            slide.is_locked_by_sequence = False

            if not slide.channel_id.restrict_sequence or is_officer:
                continue

            slide_ids_list = channel_slides_map.get(slide.channel_id.id, [])

            if slide.id in slide_ids_list:
                my_index = slide_ids_list.index(slide.id)

                if my_index > 0:
                    previous_slide_id = slide_ids_list[my_index - 1]

                    # 3. Verificamos si ese slide previo está en el set de completados
                    if previous_slide_id not in completed_slide_ids:
                        slide.is_locked_by_sequence = True

    def _check_can_access_content(self):
        super(Slide, self)._check_can_access_content()
        if self.is_locked_by_sequence:
             raise AccessError("Debes completar la lección anterior para acceder a este contenido.")

    user_attempts_count = fields.Integer(
        string="Intentos del Usuario",
        compute='_compute_user_attempts_count'
    )

    def _compute_user_attempts_count(self):
        if not self:
            return

        partner_id = self.env.user.partner_id.id
        real_slide_ids = [sid for sid in self.ids if isinstance(sid, int)]

        attempts_map = {}
        if real_slide_ids:
            # Consulta por lotes para todos los slides persistidos del recordset
            attempts = self.env['slide.quiz.attempt'].sudo().search([
                ('slide_id', 'in', real_slide_ids),
                ('partner_id', '=', partner_id)
            ])
            for att in attempts:
                current_max = attempts_map.get(att.slide_id.id, 0)
                if att.attempt_number > current_max:
                    attempts_map[att.slide_id.id] = att.attempt_number

        for slide in self:
            slide.user_attempts_count = attempts_map.get(slide.id, 0)

    user_grade = fields.Float(compute='_compute_user_grade')

    def _compute_user_grade(self):
        if not self:
            return

        partner_id = self.env.user.partner_id.id
        real_slide_ids = [sid for sid in self.ids if isinstance(sid, int)]

        grade_map = {}
        if real_slide_ids:
            # Consulta por lotes para todas las calificaciones persistidas
            grades = self.env['slide.quiz.grade'].sudo().search([
                ('slide_id', 'in', real_slide_ids),
                ('partner_id', '=', partner_id)
            ])
            grade_map = {g.slide_id.id: g.grade for g in grades}

        for slide in self:
            slide.user_grade = grade_map.get(slide.id, 0.0)

    video_interaction_ids = fields.One2many(
        'slide.video.interaction', 
        'slide_id', 
        string="Tiempos de Interacción"
    )


class SlideVideoInteraction(models.Model):
    _name = 'slide.video.interaction'
    _description = 'Registro de Tiempo de Visualización de Video'
    _order = 'date desc'

    slide_id = fields.Many2one('slide.slide', string="Contenido", ondelete='cascade')
    partner_id = fields.Many2one('res.partner', string="Participante")
    interaction_time = fields.Float(string="Segundos acumulados")
    display_time = fields.Char(string="Tiempo de Interacción", compute='_compute_display_time')
    
    date = fields.Datetime(string="Fecha", default=fields.Datetime.now)

    @api.depends('interaction_time')
    def _compute_display_time(self):
        for rec in self:
            if rec.interaction_time:
                # Convertimos los segundos a formato legible
                total_seconds = int(rec.interaction_time)
                hours = total_seconds // 3600
                minutes = (total_seconds % 3600) // 60
                seconds = total_seconds % 60
                rec.display_time = f"{hours:02d}:{minutes:02d}:{seconds:02d}"
            else:
                rec.display_time = "00:00:00"