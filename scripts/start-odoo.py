#!/usr/bin/env python3
"""Keep runtime credentials out of tracked config and process arguments."""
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
# Database HTTP management is disabled. Generate an unguessable master password
# each start unless an operator explicitly provisions one through the environment.
options['admin_passwd'] = os.environ.get('ODOO_MASTER_PASSWORD') or secrets.token_urlsafe(64)
with tempfile.NamedTemporaryFile(mode='w', prefix='cenipa-odoo-', suffix='.conf', delete=False) as runtime:
    config.write(runtime)
os.execv('/usr/bin/odoo', ['odoo', '-c', runtime.name, '--no-database-list', *sys.argv[1:]])
