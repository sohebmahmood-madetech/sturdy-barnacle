from datetime import timedelta

from django import template

register = template.Library()


@register.filter
def timedelta_minutes(value: timedelta) -> int:
    return round(value.total_seconds() / 60)
