"""
Personal Second Brain (PSB)

A personal data substrate for health, tasks, goals, lists, events, and connections.
"""

__version__ = '0.1.0'
__author__ = 'PSB Contributors'

from psb.config import config, Config
from psb.db import init_db, get_db

__all__ = [
    'config',
    'Config',
    'init_db',
    'get_db',
]
