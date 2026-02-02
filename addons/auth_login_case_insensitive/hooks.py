# -*- coding: utf-8 -*-
from odoo import api, SUPERUSER_ID
from odoo.exceptions import UserError
import logging
import psycopg2

_logger = logging.getLogger(__name__)

def post_init_hook(cr, registry):
    """
    Post-init hook to convert all existing logins to lowercase.
    It handles IntegrityError in case of duplicates (e.g. 'Admin' and 'admin').
    """
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    _logger.info("Auth Login Case Insensitive: Starting conversion of logins to lowercase...")
    
    try:
        # Savepoint ensures we can rollback this specific operation if it fails
        # without rolling back the entire module installation immediately if handled
        with env.cr.savepoint():
             env.cr.execute("UPDATE res_users SET login = LOWER(login) WHERE login IS NOT NULL AND login != LOWER(login)")
             _logger.info("Auth Login Case Insensitive: Conversion successful.")
             
    except psycopg2.IntegrityError as e:
        # This usually happens if 'User' and 'user' both exist and we try to make 'User' -> 'user'
        # We need to find the duplicates to show them to the user
        env.cr.rollback() # Rollback to state before the failed update
        
        # Identify duplicates
        env.cr.execute("""
            SELECT lower(login), array_agg(login) 
            FROM res_users 
            GROUP BY lower(login) 
            HAVING count(*) > 1
        """)
        duplicates = env.cr.fetchall()
        
        msg_lines = ["Cannot install module because the following users have conflicting case-insensitive logins:"]
        for lower_login, variants in duplicates:
            msg_lines.append(f"- '{lower_login}': found as {variants}")
        
        msg_lines.append("Please manually rename or merge these users before installing this module.")
        
        raise UserError("\n".join(msg_lines))
