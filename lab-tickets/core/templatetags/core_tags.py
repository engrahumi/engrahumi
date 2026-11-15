from django import template

register = template.Library()

PRIORITY_CLASS = {1: "p-critical", 2: "p-high", 3: "p-medium", 4: "p-low"}
STATUS_CLASS = {
    "new": "s-new", "in_progress": "s-progress", "waiting_parts": "s-waiting",
    "resolved": "s-resolved", "closed": "s-closed",
}


@register.filter
def priority_class(value):
    return PRIORITY_CLASS.get(int(value), "")


@register.filter
def status_class(value):
    return STATUS_CLASS.get(value, "")
