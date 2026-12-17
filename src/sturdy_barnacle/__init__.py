import os
import sys


def main() -> None:
    """Entry point for `uv run sturdy-barnacle <command>` (wraps manage.py)."""
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "sturdy_barnacle.settings")
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)
