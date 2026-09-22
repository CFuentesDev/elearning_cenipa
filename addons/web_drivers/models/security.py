"""Enforce the trusted edge boundary for internal users, including RPC/session reuse."""
import json
from odoo import models
from odoo.exceptions import AccessDenied
from odoo.http import request, Response


def local_admin_request():
    # Nginx overwrites this header; Odoo has no published host ports.
    marker = request.httprequest.headers.get('X-Cenipa-Admin-Network')
    if marker is not None:
        return marker == '1'
    # Direct loopback callbacks (e.g. PDF rendering) have no proxy marker.
    return request.httprequest.remote_addr in ('127.0.0.1', '::1')


class ResUsers(models.Model):
    _inherit = 'res.users'

    def _check_credentials(self, password, user_agent_env):
        if request and not self.env.user.share and not local_admin_request():
            raise AccessDenied()
        return super()._check_credentials(password, user_agent_env)


class IrHttp(models.AbstractModel):
    _inherit = 'ir.http'

    @classmethod
    def _dispatch(cls):
        if request.session.uid and not local_admin_request():
            user = request.env['res.users'].sudo().browse(request.session.uid)
            if user.exists() and not user.share:
                # Reject an already authenticated internal session from the public network.
                return Response('Acceso restringido a la red local.', status=403, content_type='text/plain; charset=utf-8')
        response = super()._dispatch()
        # JSON-RPC errors normally have HTTP 200, so proxy error pages cannot hide them.
        if isinstance(response, Response) and response.mimetype == 'application/json':
            try:
                payload = json.loads(response.get_data(as_text=True))
            except (ValueError, TypeError):
                return response
            if isinstance(payload, dict) and isinstance(payload.get('error'), dict):
                error = payload['error']
                data = error.get('data') or {}
                if not isinstance(data, dict):
                    data = {}
                safe_names = {'odoo.exceptions.ValidationError', 'odoo.exceptions.UserError', 'odoo.exceptions.AccessDenied', 'odoo.exceptions.AccessError'}
                message = data.get('message') if data.get('name') in safe_names else 'No se pudo completar la solicitud.'
                error['message'] = message
                error['data'] = {'name': data.get('name') if data.get('name') in safe_names else 'odoo.exceptions.UserError', 'message': message, 'arguments': [message]}
                response.set_data(json.dumps(payload))
        return response
