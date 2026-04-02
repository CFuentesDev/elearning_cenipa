from odoo import models, fields, api

class ParticipantEvaluation(models.Model):
    _name = 'participant.evaluation'
    _description = 'Ficha Evaluativa del Participante'
    _rec_name = 'display_name'


    tutor_id = fields.Many2one(
        'res.users', 
        string="Tutor", 
        domain="[('is_tutor', '=', True)]", 
        required=True,
        default=lambda self: self.env.user if self.env.user.is_tutor else False
    )
    
    tutor_course_ids = fields.Many2many(related='tutor_id.tutor_course_ids')
    tutor_participant_ids = fields.Many2many(related='tutor_id.slide_participant_ids')

    course_id = fields.Many2one(
        'slide.channel', 
        string="Curso", 
        domain="[('id', 'in', tutor_course_ids)]", 
        required=True
    )
    
    student_id = fields.Many2one(
        'slide.channel.partner', 
        string="Estudiante", 
        domain="[('id', 'in', tutor_participant_ids), ('channel_id', '=', course_id)]", 
        required=True
    )

    display_name = fields.Char(string="Referencia", compute="_compute_display_name", store=True)

    @api.depends('student_id', 'course_id')
    def _compute_display_name(self):
        for rec in self:
            estudiante = rec.student_id.partner_id.name if rec.student_id else 'Nuevo'
            curso = rec.course_id.name if rec.course_id else ''
            rec.display_name = f"Evaluación: {estudiante} - {curso}"

    # ==========================================
    # INDICADORES DESCRIPTIVOS
    # ==========================================
    fortalezas = fields.Html(string="Fortalezas")
    debilidades = fields.Html(string="Debilidades")

    # ==========================================
    # INDICADORES DE ACTITUD
    # ==========================================
    nivel_participacion = fields.Selection([
        ('bajo', 'Bajo'), ('medio', 'Medio'), ('alto', 'Alto')
    ], string="Nivel de Participación")
    
    ritmo_aprendizaje = fields.Selection([
        ('lento', 'Lento'), ('normal', 'Normal'), ('acelerado', 'Acelerado')
    ], string="Ritmo de Aprendizaje")
    
    autonomia = fields.Selection([
        ('dependiente', 'Dependiente'), ('colaborativo', 'Colaborativo'), ('proactivo', 'Proactivo')
    ], string="Autonomía")
    
    responsabilidad = fields.Selection([
        ('insuficiente', 'Insuficiente'), ('aceptable', 'Aceptable'), ('destacado', 'Destacado')
    ], string="Responsabilidad y Puntualidad")
    
    compromiso = fields.Selection([
        ('insuficiente', 'Insuficiente'), ('aceptable', 'Aceptable'), ('destacado', 'Destacado')
    ], string="Compromiso")

    # ==========================================
    # INDICADORES DE CONTEXTO
    # ==========================================
    calidad_conexion = fields.Selection([
        ('nula', 'Nula'), ('inestable', 'Inestable'), ('estable', 'Estable')
    ], string="Calidad de Conexión/Acceso")
    
    disponibilidad_equipo = fields.Selection([
        ('movil', 'Móvil'), ('pc_compartida', 'PC Compartida'), ('pc_propia', 'PC Propia')
    ], string="Disponibilidad de Equipo")

    # ==========================================
    # INDICADORES DE RIESGO
    # ==========================================
    riesgo_desercion = fields.Selection([
        ('bajo', 'Bajo'), ('medio', 'Medio'), ('alto', 'Alto'), ('critico', 'Crítico')
    ], string="Riesgo de Deserción")