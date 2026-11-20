#!/usr/bin/env python3
"""Inject runtime DB credentials and an ephemeral master password without storing secrets in config."""
import configparser
import os
import secrets
import sys
import tempfile

config = configparser.RawConfigParser()
config.read('/etc/odoo/odoo.conf')
options = config['options']
options['db_user'] = os.environ['USER']
options['db_password'] = os.environ['PASSWORD']
options['admin_passwd'] = os.environ.get('ODOO_MASTER_PASSWORD') or secrets.token_urlsafe(64)

with tempfile.NamedTemporaryFile(mode='w', prefix='cenipa18-odoo-', suffix='.conf', delete=False) as runtime:
    config.write(runtime)

os.execv('/usr/bin/odoo', ['odoo', '-c', runtime.name, '--no-database-list', *sys.argv[1:]])

