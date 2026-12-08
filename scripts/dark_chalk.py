#!/usr/bin/env python3
"""Editable dark-chalkboard primitives matching Simpleboard/references/style-chalk-dark.md."""
import math
from types import MappingProxyType

PALETTE = MappingProxyType({
    'board': '#272727',
    'white': '#f3f2ec',
    'muted': '#a3a6a0',
    'blue': '#5ca8ff',
    'vivid_blue': '#2382f6',
    'deep_blue': '#0c4e9b',
    'pink': '#f78b94',
    'yellow': '#efe870',
    'green': '#92d852',
    'purple': '#7d78f2',
})

DEFAULT_WASH_OPACITY = 16


def color(role):
    """Resolve a canonical dark-chalk color role; reject typos rather than guessing."""
    try:
        return PALETTE[role]
    except KeyError as exc:
        raise ValueError(f'Unknown dark-chalk color role: {role}') from exc


def wash_box(element_id, x, y, width, height, role='yellow', *,
             wash_opacity=DEFAULT_WASH_OPACITY, stroke_width=1.8, roughness=1):
    """Return [translucent_wash, crisp_outline] as two separate editable elements."""
    if any(not math.isfinite(v) or v <= 0 for v in (width, height, stroke_width)):
        raise ValueError('wash_box dimensions and stroke width must be finite and positive')
    hex_c = color(role)
    wash = {
        'id': f'{element_id}-wash', 'type': 'rectangle',
        'x': x, 'y': y, 'width': width, 'height': height,
        'strokeColor': 'transparent', 'backgroundColor': hex_c,
        'fillStyle': 'solid', 'strokeWidth': 0, 'roughness': 0,
        'opacity': wash_opacity, 'roundness': {'type': 3},
    }
    outline = {
        'id': element_id, 'type': 'rectangle',
        'x': x, 'y': y, 'width': width, 'height': height,
        'strokeColor': hex_c, 'backgroundColor': 'transparent',
        'fillStyle': 'solid', 'strokeWidth': stroke_width,
        'roughness': roughness, 'opacity': 100, 'roundness': None,
    }
    return [wash, outline]


def chalk_underline(element_id, text_box, role='yellow', *, stroke_width=2.2, offset=4.0):
    """Return a hand-drawn chalk underline skeleton neatly fitted beneath one text line."""
    x, y, w, h = (text_box[k] for k in ('x', 'y', 'width', 'height'))
    if not all(math.isfinite(v) for v in (x, y, w, h)) or w <= 0 or h <= 0:
        raise ValueError('text_box must have finite positive dimensions')
    uy = round(y + h + offset, 2)
    return {
        'id': element_id, 'type': 'line',
        'x': round(x, 2), 'y': uy,
        'width': round(w, 2), 'height': 1.0,
        'points': [[0, 0], [round(w, 2), -1.0]],
        'strokeColor': color(role), 'backgroundColor': 'transparent',
        'fillStyle': 'solid', 'strokeWidth': stroke_width,
        'roughness': 1, 'opacity': 100, 'roundness': None,
    }
