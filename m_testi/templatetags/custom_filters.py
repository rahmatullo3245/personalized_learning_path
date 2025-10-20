from django import template
import json

register = template.Library()

@register.filter
def get_item(value, key):
    """
    JSON string yoki dict dan key bo'yicha qiymat olish
    """
    if not value:
        return ""
    
    try:
        # Agar value JSON string bo'lsa
        if isinstance(value, str):
            data = json.loads(value)
        else:
            data = value
            
        return data.get(str(key), "")
    except (json.JSONDecodeError, AttributeError):
        return ""