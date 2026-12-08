#!/usr/bin/env python3
"""Editable light-ink primitives, not a layout or automatic style decision.

marker() returns an Excalidraw CLI skeleton: a closed, filled line polygon.
Insert it before the text in z-order. Bounds/color are chosen by the caller.
"""
import math
import random
from types import MappingProxyType

# Single source of truth for the light style. Values are source colors, not
# a guarantee of exact screenshot pixels; compositing and fonts affect output.
PALETTE = MappingProxyType({
    # User-approved Kakeya v6 baseline, including the original 80% tube strokes.
    'paper': '#f7f7ea', 'ink': '#25271f', 'blue': '#18538a',
    'red': '#b01c2b', 'pink': '#f7a8bd', 'green': '#88f780',
    'tube_blue': '#6bc9ef', 'tube_pink': '#f27caa', 'tube_purple': '#c69bea',
    # Kakeya uses this as a box line and a related pink underline/annotation.
    # 'focus_magenta' is retained as a backwards-compatible alias.
    'magenta': '#dd2387', 'focus_magenta': '#dd2387',
    # Supplemental candidates: visible screenshot samples, not Kakeya colors.
    'yellow': '#f8d8a8', 'peach': '#f8d8a8', 'lemon_yellow': '#faf082',
    'reference_warm_pink': '#f8b0a8', 'dark_green': '#1f7a3e',
    'highlight_blue': '#b0d8e8', 'highlight_purple': '#d8b0e8',
    'reference_bright_pink': '#f898c8', 'frame_light_blue': '#b8d8e0',
    'gray_wash': '#b8bab5',
    # Retained for compatibility: dark purple is a candidate, not a baseline.
    'purple': '#89388d', 'light_blue': '#b0d8e8', 'muted': '#4e534a',
})

TUBE_OPACITY = 80
MIN_HIGHLIGHT_CONTRAST = 4.5


def _parse_hex(hex_color):
    if not isinstance(hex_color, str):
        return None
    s = hex_color.strip().lstrip('#')
    if len(s) == 3:
        s = ''.join(ch * 2 for ch in s)
    if len(s) != 6:
        return None
    try:
        return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        return None


def _blend_rgb(fg_rgb, bg_rgb, alpha):
    return tuple(fg * alpha + bg * (1.0 - alpha) for fg, bg in zip(fg_rgb, bg_rgb))


def _relative_luminance(rgb):
    def channel(v):
        s = v / 255.0
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast_ratio(fg_hex, bg_hex, *, bg_opacity=1.0, paper_hex=None):
    """Return WCAG 2.1 contrast ratio between fg_hex and bg_hex (or None if unparseable)."""
    fg_rgb = _parse_hex(fg_hex)
    bg_rgb = _parse_hex(bg_hex)
    if fg_rgb is None or bg_rgb is None:
        return None
    if bg_opacity < 1.0:
        paper_rgb = _parse_hex(paper_hex or PALETTE['paper']) or (247, 247, 234)
        bg_rgb = _blend_rgb(bg_rgb, paper_rgb, max(0.0, min(1.0, bg_opacity)))
    l1, l2 = sorted((_relative_luminance(fg_rgb), _relative_luminance(bg_rgb)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def color(role):
    """Resolve a canonical color role; reject typos rather than guessing."""
    try:
        return PALETTE[role]
    except KeyError as exc:
        raise ValueError(f'Unknown light-ink color role: {role}') from exc


def _filled_stroke(element_id, x, y, points, color, opacity):
    """Store the path relative to its first point with correct scene dimensions."""
    start_x, start_y = points[0]
    relative = [[round(px - start_x, 2), round(py - start_y, 2)] for px, py in points]
    xs, ys = zip(*relative)
    return {'id': element_id, 'type': 'line', 'x': x + start_x, 'y': y + start_y,
            'width': round(max(xs) - min(xs), 2), 'height': round(max(ys) - min(ys), 2),
            'points': [*relative, relative[0][:]], 'strokeColor': 'transparent',
            'backgroundColor': color, 'fillStyle': 'solid', 'strokeWidth': 1,
            'roughness': 0, 'opacity': opacity}


def marker(element_id, x, y, width, height, color, seed=1):
    """Closed editable stroke silhouette with mild, deterministic edge drift.

    x/y/width/height are scene coordinates, not text metrics; caller must
    inspect alignment in the target font. The geometry is an approximation
    of marker strokes in reference images 01 and 12, not a traced original.
    """
    if not all(math.isfinite(value) for value in (x, y, width, height)) or width < height or height <= 0:
        raise ValueError('marker requires finite coordinates and width >= height > 0')
    rng = random.Random(seed)
    h, w = float(height), float(width)
    radius = h * (0.37 + rng.random() * 0.06)
    drift = h * 0.025
    n = max(3, min(14, int(w / (h * 1.5))))
    top = [[radius + (w - 2 * radius) * i / n,
            h * 0.05 + rng.uniform(-drift, drift)] for i in range(n + 1)]
    bottom = [[radius + (w - 2 * radius) * i / n,
               h * 0.95 + rng.uniform(-drift, drift)] for i in range(n, -1, -1)]
    right = [[w - radius + radius * math.cos(a), h / 2 + h * .45 * math.sin(a)]
             for a in [-math.pi/3, -math.pi/6, 0, math.pi/6, math.pi/3]]
    left = [[radius - radius * math.cos(a), h / 2 + h * .45 * math.sin(a)]
            for a in [math.pi/3, math.pi/6, 0, -math.pi/6, -math.pi/3]]
    points = [[round(px, 2), round(py, 2)] for px, py in top + right + bottom + left]
    return _filled_stroke(element_id, x, y, points, color, 100)


def focus_frame(element_id, x, y, width, height, color=PALETTE['purple'], *,
                stroke_width=1.4, roughness=1):
    """An editable formula or diagram-detail frame with caller-chosen weight."""
    if any(not math.isfinite(value) or value <= 0 for value in (width, height, stroke_width)):
        raise ValueError('frame dimensions and stroke width must be finite and positive')
    return {'id': element_id, 'type': 'rectangle', 'x': x, 'y': y,
            'width': width, 'height': height, 'strokeColor': color,
            'backgroundColor': 'transparent', 'strokeWidth': stroke_width,
            'roughness': roughness, 'roundness': None}


def marker_variant(element_id, x, y, width, height, color, style, seed=1):
    """Return editable mark skeleton(s) for a selected B, D or E family.

    The caller chooses the style and text/color relationship; seed varies only
    geometry, not meaning. Insert all returned shapes before the text element.
    """
    if not all(math.isfinite(value) for value in (x, y, width, height)) or width < height or height <= 0:
        raise ValueError('marker requires finite coordinates and width >= height > 0')
    if style not in ('B', 'D', 'E'):
        raise ValueError('style must be B, D or E')
    rng = random.Random(seed)
    if style == 'E':
        return [{'id': element_id, 'type': 'rectangle', 'x': x, 'y': y,
                 'width': width, 'height': height, 'strokeColor': 'transparent',
                 'backgroundColor': color, 'fillStyle': 'solid', 'strokeWidth': 0,
                 'roughness': 1, 'angle': rng.uniform(-0.012, 0.012),
                 'roundness': {'type': 3}, 'opacity': 100}]
    def shape(suffix, off, alpha):
        drift = 0.035
        values = [(0.015, .23+off),(.06,.10+off),(.26,.08+off),
                  (.48,.09+off),(.72,.07+off),(.96,.12+off),
                  (.99,.28+off),(.985,.74+off),(.96,.90+off),
                  (.70,.92+off),(.45,.93+off),(.22,.91+off),
                  (.03,.90+off),(0,.68+off)]
        points = [[round(width * a, 2), round(height * min(1, max(0, b + rng.uniform(-drift, drift))), 2)]
                  for a, b in values]
        return _filled_stroke(element_id + suffix, x, y, points, color, alpha)
    if style == 'B':
        return [shape('',0,100)]
    return [shape('-1',-.07,65),shape('-2',.07,65)]


def marker_for_role(element_id, x, y, width, height, role, style, seed=1):
    """Generate editable marks using a canonical palette role."""
    return marker_variant(element_id, x, y, width, height, color(role), style, seed)


def marker_behind_text(element_id, text_box, role, style='B', seed=1, *,
                       color_override=None, min_contrast=MIN_HIGHLIGHT_CONTRAST):
    """Fit a marker to one measured, unrotated line or span of text.

    The box uses scene coordinates and the rendered text advance. Pass the
    span's own bounds for inline emphasis. Keep every returned shape before
    the text in scene order and refit it if the text or font changes.
    Checks WCAG contrast when text_box includes strokeColor so low-contrast
    combinations (such as red text on pink highlight) fail early.
    """
    x, y, width, height, font_size = (
        text_box[key] for key in ('x', 'y', 'width', 'height', 'fontSize')
    )
    if (not all(math.isfinite(value) for value in (x, y, width, height, font_size))
            or min(width, height, font_size) <= 0):
        raise ValueError('text bounds and font size must be finite, with positive dimensions')
    if text_box.get('angle') or '\n' in text_box.get('text', ''):
        raise ValueError('use one unrotated line or span per text marker')

    palette_color = color(role)
    fill_color = palette_color if color_override is None else color_override
    text_color = text_box.get('strokeColor')
    if min_contrast and text_color:
        # Style D layers two 65% passes -> effective ~87.75% opacity over paper.
        eff_alpha = 0.8775 if style == 'D' else 1.0
        ratio = contrast_ratio(text_color, fill_color, bg_opacity=eff_alpha)
        if ratio is not None and ratio < min_contrast:
            raise ValueError(
                f'Low contrast ({ratio:.2f} < {min_contrast}) between text {text_color} '
                f'and {role} highlight {fill_color}; use dark ink (color("ink")) on highlights.'
            )

    mark_height = height + 0.20 * font_size
    mark_width = max(width + 0.64 * font_size, mark_height)
    return marker_variant(
        element_id, x + (width - mark_width) / 2, y + (height - mark_height) / 2,
        mark_width, mark_height, fill_color, style, seed,
    )
