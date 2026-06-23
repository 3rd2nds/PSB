#!/usr/bin/env python
"""
PSB command-line interface.

Usage:
  python -m psb init
  python -m psb config show
  python -m psb health-check
"""

from psb.cli import cli

if __name__ == '__main__':
    cli()
