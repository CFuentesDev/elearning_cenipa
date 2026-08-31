# -*- coding: utf-8 -*-
# Endurecimiento de Seguridad SUSCERTE / VenCERT: Ocultar Server Tokens (Werkzeug / Python)
try:
    import werkzeug.serving
    werkzeug.serving.WSGIRequestHandler.server_version = "nginx"
    werkzeug.serving.WSGIRequestHandler.sys_version = ""
except Exception:
    pass

from . import models
from . import controllers
