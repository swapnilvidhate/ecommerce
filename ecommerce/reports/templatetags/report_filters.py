from django import template

register = template.Library()


@register.filter
def drop_export(get_params):
    """
    Returns urlencoded GET params with the 'export' key removed,
    so we can append a fresh export=pdf/xlsx without duplicating it.
    """
    q = get_params.copy()
    q.pop("export", None)
    return q.urlencode()
