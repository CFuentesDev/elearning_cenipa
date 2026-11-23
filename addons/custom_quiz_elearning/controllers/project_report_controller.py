# -*- coding: utf-8 -*-
from odoo import http, _
from odoo.exceptions import AccessError
from odoo.http import request


class ProjectReportController(http.Controller):
    @http.route('/project/report/pdf/zip', type='http', auth='user', website=True)
    def download_projects_zip_by_state(self, project_ids=None, **kw):
        """Delega al ORM la generación del ZIP de proyectos por Estado respetando ir.rule."""
        domain = []
        if project_ids:
            ids = [int(i.strip()) for i in str(project_ids).split(',') if i.strip().isdigit()]
            if not ids:
                raise AccessError(_('No se especificaron proyectos válidos para descargar.'))
            domain = [('id', 'in', ids)]

        projects = request.env['slide.project'].search(domain)
        if not projects:
            raise AccessError(_('No tiene permisos para descargar los proyectos seleccionados o no existen.'))

        zip_bytes, zip_filename = projects._build_projects_pdf_zip_by_state()
        headers = [
            ('Content-Type', 'application/zip'),
            ('Content-Length', str(len(zip_bytes))),
            ('Content-Disposition', f'attachment; filename="{zip_filename}"'),
            ('Cache-Control', 'no-cache, no-store, must-revalidate'),
        ]
        return request.make_response(zip_bytes, headers=headers)
