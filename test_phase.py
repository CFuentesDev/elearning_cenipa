project = env['slide.project'].search([], limit=1)
print(f'PROJECT: {project.name}')
print(f'CURRENT PHASE: {project.phase_id.name}')
print(f'PHASES: {[p.name for p in project.channel_id.project_template_id.phase_ids.sorted(key=lambda p: p.sequence)]}')
deliverable = env['slide.project.deliverable'].search([('project_id', '=', project.id)], order='id desc', limit=1)
if deliverable:
    print(f'DELIVERABLE PHASE: {deliverable.phase_id.name}')
    print(f'DELIVERABLE STATE: {deliverable.state}')
