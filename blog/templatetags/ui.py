"""Template-теги дизайн-системы: иконки Lucide и вспомогательные фильтры."""

import json
from pathlib import Path

from django import template
from django.utils.html import format_html
from django.utils.safestring import mark_safe

# Иконки Lucide (lucide-static, лицензия ISC) — тот же набор, что в компонентах 21st.dev.
ICONS = json.loads((Path(__file__).with_name("lucide_icons.json")).read_text(encoding="utf-8"))

register = template.Library()


@register.simple_tag
def icon(name, css="size-4"):
    """Вставляет inline-SVG иконку: {% icon "search" "size-5 text-muted-foreground" %}."""
    paths = ICONS.get(name)
    if paths is None:
        return ""
    return format_html(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        'stroke="currentColor" stroke-width="2" stroke-linecap="round" '
        'stroke-linejoin="round" class="lucide lucide-{} {}" aria-hidden="true">{}</svg>',
        name,
        css,
        mark_safe(paths),  # пути берутся из статического файла, не из пользовательского ввода
    )


@register.filter
def initials(user):
    """Первая буква имени пользователя для аватара-заглушки."""
    name = getattr(user, "username", "") or str(user)
    return name[:1].upper() or "?"


@register.simple_tag(takes_context=True)
def query_transform(context, **kwargs):
    """Сохраняет текущие GET-параметры и меняет указанные (для пагинации и фильтров)."""
    params = context["request"].GET.copy()
    for key, value in kwargs.items():
        if value in (None, ""):
            params.pop(key, None)
        else:
            params[key] = value
    encoded = params.urlencode()
    return f"?{encoded}" if encoded else "?"
