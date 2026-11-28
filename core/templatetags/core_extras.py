from django import template

from core.forms import estado_disponibilidad


register = template.Library()


@register.filter
def get_attribute(obj, attr_name):
    return getattr(obj, attr_name, '')


@register.filter
def estado_texto(obj):
    texto, _clase = estado_disponibilidad(obj)
    return texto


@register.filter
def estado_clase(obj):
    _texto, clase = estado_disponibilidad(obj)
    return clase


@register.filter
def split(value, separator=','):
    return str(value).split(separator)


@register.filter
def get_item(mapping, key):
    try:
        return mapping[key]
    except (KeyError, TypeError):
        return None
