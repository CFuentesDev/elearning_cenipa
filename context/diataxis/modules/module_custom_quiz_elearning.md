---
title: "Módulo Odoo: custom_quiz_elearning"
type: reference
date: 2026-11-10
tags: [reference, odoo, module, custom_quiz_elearning]
status: active
---

# 📦 Módulo Odoo: `custom_quiz_elearning`

> **Raíz del Módulo:** Visión jerárquica macro de modelos ORM y controladores HTTP REST.

## 📌 Descripción General
Módulo personalizado del ecosistema CENIPA en Odoo 18.

---

## 🗄️ Modelos ORM (36)
* [Modelo `StudentDossierTest`](../models/model_StudentDossierTest.md): Modelo ORM Odoo
* [Modelo `ProjectEconomicTest`](../models/model_ProjectEconomicTest.md): Modelo ORM Odoo
* [Modelo `SlideDuplicateYoutubeTest`](../models/model_SlideDuplicateYoutubeTest.md): Modelo ORM Odoo
* [Modelo `ProjectSecurityTest`](../models/model_ProjectSecurityTest.md): Modelo ORM Odoo
* [Modelo `participant.evaluation`](../models/model_participant_evaluation.md): Ficha Evaluativa del Participante
* [Modelo `ResPartner`](../models/model_ResPartner.md): Modelo ORM Odoo
* [Modelo `SlideSlidePartnerCustom`](../models/model_SlideSlidePartnerCustom.md): Modelo ORM Odoo
* [Modelo `SlideChannelPartnerCustom`](../models/model_SlideChannelPartnerCustom.md): Modelo ORM Odoo
* [Modelo `SlideProjectPhase`](../models/model_SlideProjectPhase.md): Modelo ORM Odoo
* [Modelo `slide.project.form.template`](../models/model_slide_project_form_template.md): Plantilla de Formulario Dinámico
* [Modelo `slide.project.form.field`](../models/model_slide_project_form_field.md): Campo de Formulario Dinámico
* [Modelo `slide.project.form.field.option`](../models/model_slide_project_form_field_option.md): Opción de Campo Desplegable
* [Modelo `slide.project.form.composite.column`](../models/model_slide_project_form_composite_column.md): Columna de Tabla Compuesta
* [Modelo `slide.project.form.value`](../models/model_slide_project_form_value.md): Respuesta del Formulario
* [Modelo `slide.project.form.composite.row`](../models/model_slide_project_form_composite_row.md): Fila de Tabla Compuesta
* [Modelo `slide.project.form.composite.cell`](../models/model_slide_project_form_composite_cell.md): Celda de Tabla Compuesta
* [Modelo `cenipa.plan.transformation`](../models/model_cenipa_plan_transformation.md): Transformación (Plan de la Patria)
* [Modelo `cenipa.plan.historic_axis`](../models/model_cenipa_plan_historic_axis.md): Eje de Alineación Histórica
* [Modelo `cenipa.plan.strategic_line`](../models/model_cenipa_plan_strategic_line.md): Línea de Impulso Estratégica
* [Modelo `cenipa.plan.action_focus`](../models/model_cenipa_plan_action_focus.md): Foco de Acción
* [Modelo `cenipa.exchange.rate`](../models/model_cenipa_exchange_rate.md): Tasa de Cambio Oficial (BCV)
* [Modelo `cenipa.student.document.type`](../models/model_cenipa_student_document_type.md): Tipo de Documento / Recaudo Estudiantil CENIPA
* [Modelo `cenipa.student.document.rejection.reason`](../models/model_cenipa_student_document_rejection_reason.md): Motivo de Rechazo de Documento Estudiantil CENIPA
* [Modelo `cenipa.student.document`](../models/model_cenipa_student_document.md): Documento Probatorio de Estudiante CENIPA
* [Modelo `cenipa.student.document.reject.wizard`](../models/model_cenipa_student_document_reject_wizard.md): Asistente para Rechazar Documento Estudiantil
* [Modelo `slide.enroll.request`](../models/model_slide_enroll_request.md): Solicitud de Inscripción a Curso
* [Modelo `ResUsers`](../models/model_ResUsers.md): Modelo ORM Odoo
* [Modelo `SlideChannel`](../models/model_SlideChannel.md): Modelo ORM Odoo
* [Modelo `slide.project.phase`](../models/model_slide_project_phase.md): Fase del Proyecto
* [Modelo `Slide`](../models/model_Slide.md): Modelo ORM Odoo
* [Modelo `slide.video.interaction`](../models/model_slide_video_interaction.md): Registro de Tiempo de Visualización de Video
* [Modelo `slide.quiz.attempt`](../models/model_slide_quiz_attempt.md): Intento de Quiz eLearning
* [Modelo `slide.quiz.grade`](../models/model_slide_quiz_grade.md): Calificaciones Finales de Quiz
* [Modelo `SlideChannelPartner`](../models/model_SlideChannelPartner.md): Modelo ORM Odoo
* [Modelo `slide.project`](../models/model_slide_project.md): Proyecto de Curso
* [Modelo `slide.project.deliverable`](../models/model_slide_project_deliverable.md): Entregable del Proyecto

---

## ⚡ Controladores REST (7)
* [Controlador `CenipaStudentPortal`](../controllers/controller_cenipastudentportal.md)
* [Controlador `ProjectFormController`](../controllers/controller_projectformcontroller.md)
* [Controlador `StudentDossierController`](../controllers/controller_studentdossiercontroller.md)
* [Controlador `WebsiteSlidesCustom`](../controllers/controller_websiteslidescustom.md)
* [Controlador `SlideEnrollController`](../controllers/controller_slideenrollcontroller.md)
* [Controlador `SlideProjectController`](../controllers/controller_slideprojectcontroller.md)
* [Controlador `DatabaseBlockController`](../controllers/controller_databaseblockcontroller.md)

---

## 🔗 Enlaces Cruzados de Arquitectura
- [Estructura Financiera UAD/UEL y Workflow SIGECOF](../../sigecof_estructura_financiera_uad_uel.md)
- [Sistema Integrado SIGESP y Matriz de Integración](../../sigesp_manual_general_integracion.md)
- [Modificaciones Presupuestarias en SIGECOF](../../sigecof_modificaciones_presupuestarias.md)
