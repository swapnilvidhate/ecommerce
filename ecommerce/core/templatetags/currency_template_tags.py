from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from django import template

register = template.Library()


def _safe_decimal(value):
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return Decimal('0')


@register.simple_tag(takes_context=True)
def format_currency(context, amount):
    value = _safe_decimal(amount)
    symbol = '₹'

    value = value.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    return f"{symbol}{value}"


@register.simple_tag(takes_context=True)
def convert_amount(context, amount):
    value = _safe_decimal(amount)
    value = value.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    return value
