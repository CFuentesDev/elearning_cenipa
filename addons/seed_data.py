phase1 = env['slide.project.phase'].create({'name': 'Fase I: Diagnóstico Participativo', 'sequence': 10})
phase2 = env['slide.project.phase'].create({'name': 'Fase II: Identificación y Formulación', 'sequence': 20, 'predecessor_phase_id': phase1.id})

template = env['slide.project.form.template'].create({'name': 'Plantilla Estándar: Proyecto Socioproductivo'})

env['slide.project.form.field'].create({'template_id': template.id, 'phase_id': phase1.id, 'name': 'Nombre de la Comunidad o Sector', 'field_type': 'char', 'required': True, 'sequence': 10})
env['slide.project.form.field'].create({'template_id': template.id, 'phase_id': phase1.id, 'name': 'Problema Principal Identificado', 'field_type': 'text', 'required': True, 'sequence': 20})

sel_field = env['slide.project.form.field'].create({'template_id': template.id, 'phase_id': phase2.id, 'name': 'Tipo de Proyecto', 'field_type': 'selection', 'required': True, 'sequence': 30})
env['slide.project.form.field.option'].create([{'field_id': sel_field.id, 'name': 'Acuicultura', 'sequence': 1}, {'field_id': sel_field.id, 'name': 'Pesca Artesanal', 'sequence': 2}, {'field_id': sel_field.id, 'name': 'Procesamiento de Pescado', 'sequence': 3}])

env['slide.project.form.field'].create({'template_id': template.id, 'phase_id': phase2.id, 'name': 'Familias Beneficiadas (Aprox)', 'field_type': 'integer', 'required': False, 'sequence': 40})

env.cr.commit()
print("==============================")
print("DATA_CREATED_SUCCESSFULLY")
print("==============================")
