from django import template

register = template.Library()

@register.filter
def multiply(value, arg):
    try:
        return float(value) * float(arg)
    except:
        return ''



@register.filter
def mul(value, arg):
    try:
        return float(value) * float(arg)
    except:
        return ""
