from django import template

register = template.Library()

@register.filter
def replace(value, arg):
    """
    Replace occurrences in a string.
    Usage: {{ value|replace:"_,' '" }}
    """
    if not arg or ',' not in arg:
        return value
    
    old, new = arg.split(',', 1)
    return str(value).replace(old, new)


# Add this line at the top of your template after {% extends 'base.html' %}:
# 