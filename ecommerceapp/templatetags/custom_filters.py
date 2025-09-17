import json
from django import template

register = template.Library()

@register.filter
def format_order_items(items_json):
    try:
        items = json.loads(items_json)
        formatted_items = []
        for product_id, details in items.items():
            if isinstance(details, list) and len(details) >= 2:
                quantity = details[0]
                name = details[1]
                formatted_items.append(f"{name} (x{quantity})")
        return ", ".join(formatted_items)
    except:
        return items_json
