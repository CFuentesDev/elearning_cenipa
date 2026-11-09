"""Enforce edge security headers and sanitize JSON-RPC error responses."""
import json
from odoo import models
from odoo.http import request, Response


def local_admin_request():
    # Direct loopback callbacks (e.g. PDF rendering) or Nginx marker
    if not request:
        return True
    marker = request.httprequest.headers.get('X-Cenipa-Admin-Network')
    if marker is not None:
        return marker == '1'
    return request.httprequest.remote_addr in ('127.0.0.1', '::1')


class IrHttp(models.AbstractModel):
    _inherit = 'ir.http'

    @classmethod
    def _dispatch(cls):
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
                is_admin = False
                try:
                    if request and hasattr(request, 'env') and request.env.user:
                        is_admin = request.env.user.has_group('base.group_system') or bool(getattr(getattr(request, 'session', None), 'debug', False))
                except Exception:
                    pass
                if not is_admin:
                    safe_names = {'odoo.exceptions.ValidationError', 'odoo.exceptions.UserError', 'odoo.exceptions.AccessDenied', 'odoo.exceptions.AccessError'}
                    message = data.get('message') if data.get('name') in safe_names else 'No se pudo completar la solicitud.'
                    error['message'] = message
                    error['data'] = {'name': data.get('name') if data.get('name') in safe_names else 'odoo.exceptions.UserError', 'message': message, 'arguments': [message]}
                    response.set_data(json.dumps(payload))
        return response
