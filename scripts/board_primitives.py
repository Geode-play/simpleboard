#!/usr/bin/env python3
"""Shared Excalidraw builder primitives for Simpleboard (light-ink and dark-chalk).

Keeps coordinate math, text width estimation, z-order layering, contrast checks,
and Excalidraw schema boilerplate consistent across boards without forcing a layout.
"""
import json
import math
import unicodedata
from pathlib import Path

import dark_chalk
import light_ink
from validate_excalidraw import bounds

NOW = 1796510000000
_METRICS_PATH = Path(__file__).resolve().parent / 'vendor' / 'excalifont-metrics.json'
try:
    EXCALIFONT_METRICS = json.loads(_METRICS_PATH.read_text(encoding='utf-8'))
except OSError:
    EXCALIFONT_METRICS = {}


def est_text_width(text, font_size):
    """Width estimate matching validate_excalidraw.py using measured Excalifont metrics."""
    lines = text.split('\n')
    max_w = 0.0
    for line in lines:
        units = 0.0
        for c in line:
            if unicodedata.combining(c):
                continue
            if c in EXCALIFONT_METRICS:
                units += EXCALIFONT_METRICS[c] * 1.04
            elif unicodedata.east_asian_width(c) in 'WF':
                units += 1.0
            elif c in 'MW@%':
                units += 0.9
            elif c in " il.,:!|'":
                units += 0.35
            else:
                units += 0.68
        max_w = max(max_w, units * font_size)
    return round(max_w + 4.0, 1)


def est_text_height(text, font_size, line_height=1.25):
    lines = text.split('\n')
    return round(len(lines) * font_size * line_height + 2.0, 1)


class BoardBuilder:
    """Build valid, editable Excalidraw documents in either 'light' or 'dark' style."""

    def __init__(self, style='light', *, seed_start=1001):
        if style not in ('light', 'dark'):
            raise ValueError("style must be 'light' or 'dark'")
        self.style = style
        self.elements = []
        self._seed = seed_start
        self._frame_id = None
        self._fx = 0.0
        self._fy = 0.0
        self._fw = 1280.0
        self._fh = 720.0

    def _next_seed(self):
        self._seed += 137
        return self._seed

    def color(self, role):
        if role == 'transparent':
            return 'transparent'
        if isinstance(role, str) and role.startswith('#'):
            return role
        return light_ink.color(role) if self.style == 'light' else dark_chalk.color(role)

    @property
    def bg_color(self):
        return light_ink.color('paper') if self.style == 'light' else dark_chalk.color('board')

    @property
    def default_ink(self):
        return 'ink' if self.style == 'light' else 'white'

    def _base(self, eid, etype, x, y, w, h, frame_id, **extra):
        el = {
            'id': eid,
            'type': etype,
            'x': round(x, 2),
            'y': round(y, 2),
            'width': round(w, 2),
            'height': round(h, 2),
            'angle': 0,
            'strokeColor': self.color(self.default_ink),
            'backgroundColor': 'transparent',
            'fillStyle': 'solid',
            'strokeWidth': 2,
            'strokeStyle': 'solid',
            'roughness': 1,
            'opacity': 100,
            'groupIds': [],
            'frameId': frame_id,
            'roundness': None,
            'seed': self._next_seed(),
            'version': 1,
            'versionNonce': self._next_seed(),
            'isDeleted': False,
            'boundElements': None,
            'updated': NOW,
            'link': None,
            'locked': False,
        }
        el.update(extra)
        return el

    def _wrap_skeleton(self, skel):
        el = self._base(
            skel['id'], skel['type'], skel['x'], skel['y'],
            skel['width'], skel['height'], self._frame_id,
            strokeColor=skel.get('strokeColor', 'transparent'),
            backgroundColor=skel.get('backgroundColor', 'transparent'),
            fillStyle=skel.get('fillStyle', 'solid'),
            strokeWidth=skel.get('strokeWidth', 1),
            roughness=skel.get('roughness', 0),
            opacity=skel.get('opacity', 100),
            angle=skel.get('angle', 0),
            roundness=skel.get('roundness', None),
        )
        if 'points' in skel:
            el['points'] = skel['points']
            el['lastCommittedPoint'] = None
            el['startBinding'] = None
            el['endBinding'] = None
            el['startArrowhead'] = None
            el['endArrowhead'] = None
        return el

    def use_free_canvas(self):
        self._frame_id = None
        self._fx = 0.0
        self._fy = 0.0
        return self

    def add_frame(self, fid, x, y, name, *, width=1280, height=720):
        stroke = '#555555' if self.style == 'light' else '#666666'
        fr = self._base(
            fid, 'frame', x, y, width, height, None,
            strokeColor=stroke, strokeWidth=2, roughness=0, name=name,
        )
        self.elements.append(fr)
        self._frame_id = fid
        self._fx, self._fy, self._fw, self._fh = float(x), float(y), float(width), float(height)
        return fr

    def text(self, eid, lx, ly, content, *, font_size=21, role=None,
             align='left', centered_at=None, line_height=1.25, width=None):
        w = width if width is not None else est_text_width(content, font_size)
        h = est_text_height(content, font_size, line_height)
        if centered_at is not None:
            lx = centered_at - w / 2.0
            align = 'center'
        el = self._base(
            eid, 'text', self._fx + lx, self._fy + ly, w, h, self._frame_id,
            strokeColor=self.color(role or self.default_ink),
            strokeWidth=1,
            text=content,
            originalText=content,
            fontSize=font_size,
            fontFamily=5,
            textAlign=align,
            verticalAlign='top',
            containerId=None,
            autoResize=True,
            lineHeight=line_height,
        )
        self.elements.append(el)
        return el

    def highlighted_text(self, eid, lx, ly, content, highlight_role, *,
                         font_size=21, role=None, style='B', seed=1,
                         centered_at=None, width=None):
        """Place high-contrast text over a light-ink highlighter (or dark-chalk underline)."""
        w = width if width is not None else est_text_width(content, font_size)
        h = est_text_height(content, font_size, 1.25)
        align = 'left'
        if centered_at is not None:
            lx = centered_at - w / 2.0
            align = 'center'
        text_el = self._base(
            eid, 'text', self._fx + lx, self._fy + ly, w, h, self._frame_id,
            strokeColor=self.color(role or self.default_ink),
            strokeWidth=1,
            text=content,
            originalText=content,
            fontSize=font_size,
            fontFamily=5,
            textAlign=align,
            verticalAlign='top',
            containerId=None,
            autoResize=True,
            lineHeight=1.25,
        )
        if self.style == 'light':
            for m in light_ink.marker_behind_text(f'{eid}-hl', text_el, highlight_role, style=style, seed=seed):
                self.elements.append(self._wrap_skeleton(m))
            self.elements.append(text_el)
        else:
            text_el['strokeColor'] = self.color(highlight_role)
            self.elements.append(text_el)
            ul_box = dict(text_el, width=round(self._advance_width(content, font_size) + 2.0, 1))
            ul = dark_chalk.chalk_underline(f'{eid}-ul', ul_box, highlight_role)
            self.elements.append(self._wrap_skeleton(ul))
        return text_el

    def inline_line(self, eid, lx, ly, spans, *, font_size=21, centered_at=None):
        """Lay out one editable line of strings or {text, role, highlight_role} spans.

        Supply spaces at phrase boundaries. Pass centered_at to center the full
        mixed line horizontally. Returns the generated elements and end_lx.
        """
        norm = [{'text': s} if isinstance(s, str) else s for s in spans]
        if any('\n' in s['text'] or '\r' in s['text'] for s in norm):
            raise ValueError('inline_line expects one line of text')
        if centered_at is not None:
            total_w = sum(self._advance_width(s['text'], font_size) for s in norm)
            lx = centered_at - total_w / 2.0
        cursor = float(lx)
        start = len(self.elements)
        seed = self._seed
        try:
            for idx, span in enumerate(norm):
                content = span['text']
                phrase = content.strip(' ')
                leading = len(content) - len(content.lstrip(' '))
                cursor += self._advance_width(content[:leading], font_size)
                if not phrase:
                    continue
                span_id = f'{eid}-{idx}'
                role = span.get('role')
                highlight = span.get('highlight_role')
                if highlight:
                    self.highlighted_text(span_id, cursor, ly, phrase, highlight,
                                          font_size=font_size, role=role,
                                          style=span.get('style', 'B'),
                                          seed=span.get('seed', idx + 1))
                else:
                    self.text(span_id, cursor, ly, phrase, font_size=font_size, role=role)
                cursor += self._advance_width(content[leading:], font_size)
        except (ValueError, TypeError, KeyError):
            del self.elements[start:]
            self._seed = seed
            raise

        created = self.elements[start:]
        if self.style == 'light':
            # A marker can extend into a neighboring span's space. Keep all ink above it.
            created.sort(key=lambda el: el['type'] == 'text')
            self.elements[start:] = created
        for el in created:
            el['groupIds'] = [f'grp-{eid}']
        return {'elements': created, 'end_lx': round(cursor, 2)}

    def underline(self, eid, text_el, role, *, stroke_width=2.2, offset=4.0):
        x, y, w, h = text_el['x'], text_el['y'], text_el['width'], text_el['height']
        return self.line(
            eid,
            [(x - self._fx, y - self._fy + h + offset), (x - self._fx + w, y - self._fy + h + offset - 1)],
            role=role, stroke_width=stroke_width,
        )

    def focus_box(self, eid, lx, ly, w, h, role=None, *, stroke_width=2.0, wash_opacity=14):
        if self.style == 'light':
            sk = light_ink.focus_frame(
                eid, self._fx + lx, self._fy + ly, w, h,
                color=self.color(role or 'purple'), stroke_width=stroke_width,
            )
            el = self._wrap_skeleton(sk)
            self.elements.append(el)
            return el
        skels = dark_chalk.wash_box(
            eid, self._fx + lx, self._fy + ly, w, h,
            role=role or 'yellow', wash_opacity=wash_opacity, stroke_width=stroke_width,
        )
        created = [self._wrap_skeleton(s) for s in skels]
        self.elements.extend(created)
        return created[-1]

    def box_around(self, eid, elements, *, pad=12, role=None, stroke_width=2.0, wash_opacity=14):
        """Fit a focus box to existing elements on the active frame or free canvas."""
        elements = list(elements)
        if not elements or any(el.get('frameId') != self._frame_id for el in elements):
            raise ValueError('box_around expects elements on the active frame or canvas')
        if not math.isfinite(pad) or pad <= 0:
            raise ValueError('box_around padding must be finite and positive')

        targets = {id(el) for el in elements}
        indices = [i for i, el in enumerate(self.elements) if id(el) in targets]
        if len(indices) != len(targets):
            raise ValueError('box_around expects existing elements from this board')

        left, top, right, bottom = zip(*(bounds(el) for el in elements))
        x, y = min(left) - pad, min(top) - pad
        start = len(self.elements)
        outline = self.focus_box(eid, x - self._fx, y - self._fy,
                                 max(right) + pad - x, max(bottom) + pad - y, role,
                                 stroke_width=stroke_width, wash_opacity=wash_opacity)
        created = self.elements[start:]
        del self.elements[start:]
        self.elements[indices[0]:indices[0]] = created
        return outline

    def rect(self, eid, lx, ly, w, h, *, role=None, bg='transparent',
             stroke_width=2.0, stroke_style='solid', opacity=100,
             angle=0, roughness=1, roundness=None, fill_style='solid'):
        """Editable rectangle supporting rotation angles and Excalidraw fill styles."""
        el = self._base(
            eid, 'rectangle', self._fx + lx, self._fy + ly, w, h, self._frame_id,
            strokeColor=self.color(role or self.default_ink),
            backgroundColor=self.color(bg) if bg != 'transparent' else 'transparent',
            fillStyle=fill_style,
            strokeWidth=stroke_width,
            strokeStyle=stroke_style,
            opacity=opacity,
            angle=angle,
            roughness=roughness,
            roundness=roundness,
        )
        self.elements.append(el)
        return el

    def curly_brace(self, eid, p1, p2, *, orientation='down', depth=12.0,
                    role=None, stroke_width=1.8):
        """Hand-drawn curly brace spanning from p1 to p2 (orientation: down|up|right|left)."""
        x1, y1 = p1
        x2, y2 = p2
        if orientation in ('down', 'up'):
            sgn = 1.0 if orientation == 'down' else -1.0
            xm = (x1 + x2) / 2.0
            dx = x2 - x1
            pts = [
                (x1, y1),
                (x1 + dx * 0.05, y1 + sgn * depth * 0.55),
                (x1 + dx * 0.25, y1 + sgn * depth * 0.55),
                (xm - dx * 0.06, y1 + sgn * depth * 0.62),
                (xm, y1 + sgn * depth),
                (xm + dx * 0.06, y1 + sgn * depth * 0.62),
                (x2 - dx * 0.25, y1 + sgn * depth * 0.55),
                (x2 - dx * 0.05, y1 + sgn * depth * 0.55),
                (x2, y2),
            ]
        else:
            sgn = 1.0 if orientation == 'right' else -1.0
            ym = (y1 + y2) / 2.0
            dy = y2 - y1
            pts = [
                (x1, y1),
                (x1 + sgn * depth * 0.55, y1 + dy * 0.05),
                (x1 + sgn * depth * 0.55, y1 + dy * 0.25),
                (x1 + sgn * depth * 0.62, ym - dy * 0.06),
                (x1 + sgn * depth, ym),
                (x1 + sgn * depth * 0.62, ym + dy * 0.06),
                (x1 + sgn * depth * 0.55, y2 - dy * 0.25),
                (x1 + sgn * depth * 0.55, y2 - dy * 0.05),
                (x2, y2),
            ]
        return self.smooth_curve(eid, pts, role=role or self.default_ink,
                                 stroke_width=stroke_width, closed=False, samples=4)

    _COMBINING_ACCENTS = {
        '\u20d7': 'vec',   # combining right arrow above (E⃗)
        '\u0302': 'hat',   # combining circumflex above (r̂, f̂)
        '\u0307': 'dot',   # combining dot above (q̇, ẋ)
        '\u0308': 'ddot',  # combining diaeresis above (ẍ, θ̈)
        '\u0304': 'bar',   # combining macron above (ψ̄, x̄)
    }
    _ACCENT_COMMANDS = ('vec', 'hat', 'dot', 'ddot', 'bar')
    _TALL_GLYPHS = set('ABCDEFGHIJKLMNOPQRSTUVWXYZbdfhkltℓΓΔΘΛΞΠΣΦΨΩℏħℒℋℰℬℱℳ𝒩𝒫𝒬ℛℝℤℂℕℚ𝔽ℙℍ∂∇')

    @staticmethod
    def _read_braced(expr, open_idx):
        """Read a balanced {...} group starting at open_idx; return (content, next_idx) or (None, -1)."""
        if open_idx >= len(expr) or expr[open_idx] != '{':
            return None, -1
        depth = 0
        for idx in range(open_idx, len(expr)):
            ch = expr[idx]
            if ch == '{':
                depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0:
                    return expr[open_idx + 1:idx], idx + 1
        return None, -1

    @classmethod
    def _has_math_markup(cls, expr):
        if any(ch in expr for ch in ('_', '^', '[[', '\\')):
            return True
        return any(ch in cls._COMBINING_ACCENTS for ch in expr)

    @classmethod
    def _parse_math_tokens(cls, expr):
        """Parse lightweight inline math into structured tokens.

        Supports:
          - _x or _{...} (balanced braces, recursive) -> ('sub', content)
          - ^x or ^{...} (balanced braces, recursive) -> ('sup', content)
          - \\frac{num}{den}                           -> ('frac', (num, den))
          - \\vec{x}, \\hat{x}, \\dot{x}, \\ddot{x}, \\bar{x} -> ('accent', (kind, base))
          - Unicode combining accents (E⃗, r̂, q̇, ẍ, ψ̄) -> ('accent', (kind, base))
          - [[tallbox:blue]] / [[sqbox:red]]          -> ('shape', spec)
          - plain runs                                -> ('main', text)
        """
        tokens = []
        i, n = 0, len(expr)
        buf = []

        def flush():
            if buf:
                tokens.append(('main', ''.join(buf)))
                buf.clear()

        while i < n:
            ch = expr[i]
            if ch == '\\':
                if expr.startswith('\\frac{', i):
                    num, after_num = cls._read_braced(expr, i + 5)
                    if num is not None and after_num < n and expr[after_num] == '{':
                        den, after_den = cls._read_braced(expr, after_num)
                        if den is not None:
                            flush()
                            tokens.append(('frac', (num, den)))
                            i = after_den
                            continue
                matched_cmd = False
                for cmd in cls._ACCENT_COMMANDS:
                    prefix = f'\\{cmd}{{'
                    if expr.startswith(prefix, i):
                        inner, after = cls._read_braced(expr, i + len(prefix) - 1)
                        if inner is not None:
                            flush()
                            tokens.append(('accent', (cmd, inner)))
                            i = after
                            matched_cmd = True
                            break
                if matched_cmd:
                    continue
            if ch in ('_', '^') and i + 1 < n:
                flush()
                kind = 'sub' if ch == '_' else 'sup'
                if expr[i + 1] == '{':
                    inner, after = cls._read_braced(expr, i + 1)
                    if inner is not None:
                        tokens.append((kind, inner))
                        i = after
                        continue
                tokens.append((kind, expr[i + 1]))
                i += 2
                continue
            if expr.startswith('[[', i):
                end = expr.find(']]', i + 2)
                if end != -1:
                    flush()
                    tokens.append(('shape', expr[i + 2:end]))
                    i = end + 2
                    continue
            if i + 1 < n and expr[i + 1] in cls._COMBINING_ACCENTS:
                flush()
                tokens.append(('accent', (cls._COMBINING_ACCENTS[expr[i + 1]], ch)))
                i += 2
                continue
            buf.append(ch)
            i += 1
        flush()
        return tokens

    @staticmethod
    def _advance_width(text, font_size):
        """Exact Excalifont glyph advance using bundled vendor metrics (with CJK fallback)."""
        units = 0.0
        for c in text:
            if unicodedata.combining(c):
                continue
            elif c in EXCALIFONT_METRICS:
                units += EXCALIFONT_METRICS[c]
            elif unicodedata.east_asian_width(c) in 'WF':
                units += 1.0
            else:
                units += 0.58
        return units * font_size

    def _draw_math_accent(self, eid_prefix, lx, ly, accent_kind, base, font_size, role, gid):
        """Render a base math symbol with a crisp, font-independent hand-drawn accent above it."""
        adv = self._advance_width(base, font_size)
        box_w = max(adv + 2.0, est_text_width(base, font_size))
        base_el = self.text(f'{eid_prefix}-b', lx, ly, base, font_size=font_size, role=role, width=round(box_w, 1))
        created = [base_el]

        is_tall = any(c in self._TALL_GLYPHS or c.isupper() for c in base)
        ay = ly + (0.02 if is_tall else 0.16) * font_size
        cx = lx + adv / 2.0
        sw = round(max(1.3, font_size * 0.072), 2)

        if accent_kind == 'vec':
            span = max(min(adv * 0.96, font_size * 0.76) if len(base) == 1 else adv * 1.02, font_size * 0.46)
            x1 = cx - span / 2.0
            x2 = cx + span / 2.0
            tip_dx = max(3.0, font_size * 0.16)
            tip_dy = max(2.2, font_size * 0.10)
            shaft = self.line(f'{eid_prefix}-va', [(x1, ay), (x2, ay)],
                              role=role, stroke_width=sw)
            shaft['roughness'] = 0.4
            head = self.line(f'{eid_prefix}-vh', [
                (x2 - tip_dx, ay - tip_dy),
                (x2, ay),
                (x2 - tip_dx, ay + tip_dy),
            ], role=role, stroke_width=sw)
            head['roughness'] = 0.3
            created.extend([shaft, head])
        elif accent_kind == 'hat':
            hw = max(adv * 0.38, font_size * 0.18)
            h_rise = max(3.2, font_size * 0.14)
            hat_el = self.line(f'{eid_prefix}-ht', [
                (cx - hw, ay + h_rise * 0.35),
                (cx, ay - h_rise * 0.65),
                (cx + hw, ay + h_rise * 0.35),
            ], role=role, stroke_width=sw)
            hat_el['roughness'] = 0.35
            created.append(hat_el)
        elif accent_kind == 'bar':
            hw = max(adv * 0.48, font_size * 0.20)
            bar_el = self.line(f'{eid_prefix}-br', [(cx - hw, ay), (cx + hw, ay)],
                               role=role, stroke_width=sw)
            bar_el['roughness'] = 0.4
            created.append(bar_el)
        elif accent_kind == 'dot':
            r = round(max(1.6, font_size * 0.075), 2)
            dot_el = self.ellipse(f'{eid_prefix}-dt', cx - r, ay - r, 2 * r, 2 * r,
                                  role=role, bg=role, stroke_width=0.6, roughness=0)
            created.append(dot_el)
        elif accent_kind == 'ddot':
            r = round(max(1.5, font_size * 0.07), 2)
            sep = max(2.8, font_size * 0.14)
            d1 = self.ellipse(f'{eid_prefix}-d1', cx - sep - r, ay - r, 2 * r, 2 * r,
                              role=role, bg=role, stroke_width=0.6, roughness=0)
            d2 = self.ellipse(f'{eid_prefix}-d2', cx + sep - r, ay - r, 2 * r, 2 * r,
                              role=role, bg=role, stroke_width=0.6, roughness=0)
            created.extend([d1, d2])

        if gid:
            for el in created:
                el['groupIds'] = [gid]
        return created, adv

    def measure_math(self, expr, *, font_size=22, sub_scale=0.66, _depth=0):
        """Measure exact advance width of a math_text() expression without creating elements."""
        tokens = self._parse_math_tokens(expr)
        sub_sz = max(10.0, round(font_size * sub_scale, 1))
        space_adv = EXCALIFONT_METRICS.get(' ', 0.33) * font_size
        cursor_x = 0.0
        idx = 0
        while idx < len(tokens):
            kind, val = tokens[idx]
            if kind == 'shape':
                shape_kind = val.split(':')[0]
                sw = round(font_size * 0.42, 1) if shape_kind == 'tallbox' else round(font_size * 0.92, 1)
                cursor_x += font_size * 0.14 + sw + font_size * 0.18
                idx += 1
            elif kind == 'accent':
                _, base = val
                if base:
                    cursor_x += self._advance_width(base, font_size)
                idx += 1
            elif kind == 'frac':
                num, den = val
                frac_fs = max(12.0, round(font_size * 0.90, 1))
                nw = self.measure_math(num, font_size=frac_fs, _depth=_depth) if self._has_math_markup(num) else self._advance_width(num, frac_fs)
                dw = self.measure_math(den, font_size=frac_fs, _depth=_depth) if self._has_math_markup(den) else self._advance_width(den, frac_fs)
                bw = max(nw, dw) + 12.0
                cursor_x += font_size * 0.16 + bw + font_size * 0.16
                idx += 1
            elif kind == 'main':
                lead_sp = len(val) - len(val.lstrip(' '))
                trail_sp = len(val) - len(val.rstrip(' '))
                core = val.strip(' ')
                cursor_x += lead_sp * space_adv
                if core:
                    cursor_x += self._advance_width(core, font_size) + trail_sp * space_adv
                idx += 1
            else:
                pair = [(kind, val)]
                if idx + 1 < len(tokens) and tokens[idx + 1][0] in ('sub', 'sup') and tokens[idx + 1][0] != kind:
                    pair.append(tokens[idx + 1])
                non_empty = [(k, v) for k, v in pair if v]
                if non_empty:
                    cursor_x += font_size * 0.02
                    max_adv = 0.0
                    for p_kind, p_val in non_empty:
                        x_off = font_size * 0.04 if (len(non_empty) == 2 and p_kind == 'sup') else 0.0
                        if self._has_math_markup(p_val) and _depth < 2:
                            adv = self.measure_math(p_val, font_size=sub_sz, sub_scale=0.72, _depth=_depth + 1)
                        else:
                            adv = self._advance_width(p_val, sub_sz)
                        max_adv = max(max_adv, adv + x_off)
                    cursor_x += max_adv + font_size * 0.06
                idx += len(pair)
        return round(cursor_x, 2)

    def math_text(self, eid, lx, ly, expr, *, font_size=22, role=None,
                  sub_scale=0.66, group=True, centered_at=None, _depth=0, _gid=None):
        """Render inline math with true positioned subscripts, superscripts, accents, fractions & boxes.

        Supports recursive nested scripts (e^{-x^2}, e^{-E_i/(k_B T)}, a_{i_{k}}), inline stacked
        fractions (\\frac{num}{den}), drawn physics accents (\\vec{E} / E⃗, \\hat{r} / r̂, \\dot{q} / q̇,
        \\ddot{x} / ẍ, \\bar{ψ} / ψ̄), and inline box glyphs ([[tallbox:blue]], [[sqbox:red]]).
        """
        if centered_at is not None:
            lx = centered_at - self.measure_math(expr, font_size=font_size, sub_scale=sub_scale, _depth=_depth) / 2.0
        tokens = self._parse_math_tokens(expr)
        r = role or self.default_ink
        needs_group = len(tokens) > 1 or any(k in ('accent', 'frac') for k, _ in tokens)
        gid = _gid if _gid is not None else (f'grp-{eid}' if (group and needs_group) else None)
        cursor_x = float(lx)
        created = []
        sub_sz = max(10.0, round(font_size * sub_scale, 1))
        space_adv = EXCALIFONT_METRICS.get(' ', 0.33) * font_size
        min_x, min_y = float('inf'), float('inf')
        max_x, max_y = float('-inf'), float('-inf')

        def track(el, right_override=None):
            nonlocal min_x, min_y, max_x, max_y
            a, b, c, d = bounds(el)
            min_x = min(min_x, a)
            min_y = min(min_y, b)
            max_x = max(max_x, right_override if right_override is not None else c)
            max_y = max(max_y, d)

        idx = 0
        while idx < len(tokens):
            kind, val = tokens[idx]
            if kind == 'shape':
                parts = val.split(':')
                shape_kind = parts[0]
                shape_role = parts[1] if len(parts) > 1 else 'blue'
                if shape_kind == 'tallbox':
                    sw, sh = round(font_size * 0.42, 1), round(font_size * 1.25, 1)
                    sy = ly - font_size * 0.04
                else:  # sqbox
                    sw, sh = round(font_size * 0.92, 1), round(font_size * 0.92, 1)
                    sy = ly + font_size * 0.14
                cursor_x += font_size * 0.14
                el = self.rect(f'{eid}-sh{idx}', cursor_x, sy, sw, sh,
                               role=shape_role, stroke_width=1.8)
                if gid:
                    el['groupIds'] = [gid]
                created.append(el)
                track(el)
                cursor_x += sw + font_size * 0.18
                idx += 1
                continue

            if kind == 'accent':
                accent_kind, base = val
                if base:
                    acc_els, adv = self._draw_math_accent(
                        f'{eid}-ac{idx}', cursor_x, ly, accent_kind, base, font_size, r, gid,
                    )
                    created.extend(acc_els)
                    track(acc_els[0], right_override=acc_els[0]['x'] + adv)
                    for ael in acc_els[1:]:
                        track(ael)
                    cursor_x += adv
                idx += 1
                continue

            if kind == 'frac':
                num, den = val
                frac_fs = max(12.0, round(font_size * 0.90, 1))
                nw = self.measure_math(num, font_size=frac_fs, _depth=_depth) if self._has_math_markup(num) else self._advance_width(num, frac_fs)
                dw = self.measure_math(den, font_size=frac_fs, _depth=_depth) if self._has_math_markup(den) else self._advance_width(den, frac_fs)
                bw = max(nw, dw) + 12.0
                cursor_x += font_size * 0.16
                cx = cursor_x + bw / 2.0
                cy = ly + font_size * 0.54
                finfo = self.math_frac(f'{eid}-fr{idx}', cx, cy, num, den,
                                       font_size=frac_fs, role=r, return_info=True, _gid=gid)
                created.extend(finfo['elements'])
                min_x = min(min_x, finfo['x'])
                min_y = min(min_y, finfo['y'])
                max_x = max(max_x, finfo['x'] + finfo['width'])
                max_y = max(max_y, finfo['y'] + finfo['height'])
                cursor_x += bw + font_size * 0.16
                idx += 1
                continue

            if kind == 'main':
                lead_sp = len(val) - len(val.lstrip(' '))
                trail_sp = len(val) - len(val.rstrip(' '))
                core = val.strip(' ')
                cursor_x += lead_sp * space_adv
                if not core:
                    idx += 1
                    continue
                fs = font_size
                ty = ly
                adv = self._advance_width(core, fs)
                box_w = max(adv + 2.0, est_text_width(core, fs))
                el = self.text(f'{eid}-t{idx}', cursor_x, ty, core,
                               font_size=fs, role=r, width=round(box_w, 1))
                if gid:
                    el['groupIds'] = [gid]
                created.append(el)
                track(el, right_override=el['x'] + adv)
                cursor_x += adv + trail_sp * space_adv
                idx += 1
                continue

            # Subscript and/or Superscript (stack adjacent sub+sup on the same base)
            fs = sub_sz
            pair = [(idx, kind, val)]
            if idx + 1 < len(tokens) and tokens[idx + 1][0] in ('sub', 'sup') and tokens[idx + 1][0] != kind:
                pair.append((idx + 1, tokens[idx + 1][0], tokens[idx + 1][1]))
            non_empty = [(p_idx, p_kind, p_val) for p_idx, p_kind, p_val in pair if p_val]
            if non_empty:
                cursor_x += font_size * 0.02
                max_adv = 0.0
                for p_idx, p_kind, p_val in non_empty:
                    ty = ly + font_size * 0.48 if p_kind == 'sub' else ly - font_size * 0.24
                    x_off = font_size * 0.04 if (len(non_empty) == 2 and p_kind == 'sup') else 0.0
                    if self._has_math_markup(p_val) and _depth < 2:
                        sub_info = self.math_text(
                            f'{eid}-t{p_idx}', cursor_x + x_off, ty, p_val,
                            font_size=fs, role=r, sub_scale=0.72,
                            group=False, _depth=_depth + 1, _gid=gid,
                        )
                        created.extend(sub_info['elements'])
                        min_x = min(min_x, sub_info['x'])
                        min_y = min(min_y, sub_info['y'])
                        max_x = max(max_x, sub_info['x'] + sub_info['width'])
                        max_y = max(max_y, sub_info['y'] + sub_info['height'])
                        adv = sub_info['end_lx'] - (cursor_x + x_off)
                    else:
                        adv = self._advance_width(p_val, fs)
                        box_w = max(adv + 2.0, est_text_width(p_val, fs))
                        el = self.text(f'{eid}-t{p_idx}', cursor_x + x_off, ty, p_val,
                                       font_size=fs, role=r, width=round(box_w, 1))
                        if gid:
                            el['groupIds'] = [gid]
                        created.append(el)
                        track(el, right_override=el['x'] + adv)
                    max_adv = max(max_adv, adv + x_off)
                cursor_x += max_adv + font_size * 0.06
            idx += len(pair)

        if not created:
            min_x, min_y = self._fx + lx, self._fy + ly
            max_x, max_y = min_x + 1.0, min_y + 1.0

        return {
            'x': round(min_x, 2),
            'y': round(min_y, 2),
            'width': round(max(1.0, max_x - min_x), 2),
            'height': round(max(1.0, max_y - min_y), 2),
            'fontSize': font_size,
            'strokeColor': self.color(r),
            'end_lx': round(cursor_x, 2),
            'elements': created,
        }

    def highlighted_math(self, eid, lx, ly, expr, highlight_role, *,
                         font_size=22, role=None, style='B', seed=1, centered_at=None):
        """Render math_text with a fitted light-ink highlighter or dark-chalk color + underline."""
        insert_pos = len(self.elements)
        eff_role = highlight_role if (self.style == 'dark' and role is None) else role
        info = self.math_text(eid, lx, ly, expr, font_size=font_size, role=eff_role, centered_at=centered_at)
        if self.style == 'light':
            box = {
                'x': info['x'], 'y': info['y'],
                'width': info['width'], 'height': info['height'],
                'fontSize': font_size, 'strokeColor': info['strokeColor'],
            }
            marks = [self._wrap_skeleton(m) for m in
                     light_ink.marker_behind_text(f'{eid}-hl', box, highlight_role, style=style, seed=seed)]
            for offset, m in enumerate(marks):
                self.elements.insert(insert_pos + offset, m)
            info['elements'] = marks + info['elements']
        else:
            ul_box = {
                'x': info['x'],
                'y': info['y'],
                'width': round(info['width'] + 2.0, 1),
                'height': info['height'],
            }
            ul = self._wrap_skeleton(dark_chalk.chalk_underline(f'{eid}-ul', ul_box, highlight_role))
            gid = f'grp-{eid}'
            ul['groupIds'] = [gid]
            for el in info['elements']:
                if not el.get('groupIds'):
                    el['groupIds'] = [gid]
            self.elements.append(ul)
            info['elements'] = info['elements'] + [ul]
        return info

    def ellipse(self, eid, lx, ly, w, h, *, role=None, bg='transparent',
                stroke_width=2.2, stroke_style='solid', opacity=100,
                wash_opacity=0, angle=0, roughness=1, fill_style='solid'):
        col = self.color(role if role is not None else 'blue')
        if wash_opacity > 0:
            self.elements.append(self._base(
                f'{eid}-wash', 'ellipse', self._fx + lx, self._fy + ly, w, h, self._frame_id,
                strokeColor='transparent', backgroundColor=col, strokeWidth=0,
                roughness=0, opacity=wash_opacity, angle=angle,
            ))
        el = self._base(
            eid, 'ellipse', self._fx + lx, self._fy + ly, w, h, self._frame_id,
            strokeColor=col,
            backgroundColor=self.color(bg) if bg != 'transparent' else 'transparent',
            fillStyle=fill_style,
            strokeWidth=stroke_width,
            strokeStyle=stroke_style,
            opacity=opacity,
            angle=angle,
            roughness=roughness,
        )
        self.elements.append(el)
        return el

    def smooth_curve(self, eid, ctrl_pts, *, role=None, bg='transparent',
                     stroke_width=2.4, closed=False, samples=6, opacity=100,
                     roughness=1, fill_style='solid'):
        """Subdivide control points with Catmull-Rom splines for organic curves."""
        pts = list(ctrl_pts)
        n = len(pts)
        if n < 3:
            return self.line(eid, pts, role=role, stroke_width=stroke_width, opacity=opacity)
        out = []
        seg_count = n if closed else n - 1
        for i in range(seg_count):
            p0 = pts[(i - 1) % n] if closed else pts[max(0, i - 1)]
            p1 = pts[i % n]
            p2 = pts[(i + 1) % n]
            p3 = pts[(i + 2) % n] if closed else pts[min(n - 1, i + 2)]
            for s in range(samples):
                t = s / float(samples)
                t2, t3 = t * t, t * t * t
                x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                           (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
                           (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
                y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                           (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
                           (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
                out.append((x, y))
        out.append(out[0] if closed else pts[-1])
        x0, y0 = out[0]
        rel = [[round(px - x0, 2), round(py - y0, 2)] for px, py in out]
        xs, ys = [p[0] for p in rel], [p[1] for p in rel]
        el = self._base(
            eid, 'line', self._fx + x0, self._fy + y0,
            max(xs) - min(xs), max(ys) - min(ys), self._frame_id,
            points=rel,
            strokeColor=self.color(role if role is not None else self.default_ink),
            backgroundColor=self.color(bg) if bg != 'transparent' else 'transparent',
            fillStyle=fill_style,
            strokeWidth=stroke_width,
            roughness=roughness,
            opacity=opacity,
            roundness=None,
            lastCommittedPoint=None, startBinding=None, endBinding=None,
            startArrowhead=None, endArrowhead=None,
        )
        self.elements.append(el)
        return el

    def wavy_line(self, eid, p1, p2, *, role=None, stroke_width=1.8,
                  amplitude=2.4, waves=10, opacity=80):
        """Hand-drawn wavy/spring chalk line between two points."""
        dx, dy = p2[0] - p1[0], p2[1] - p1[1]
        dist = math.hypot(dx, dy)
        if dist < 1e-3:
            return self.line(eid, [p1, p2], role=role, stroke_width=stroke_width, opacity=opacity)
        nx, ny = -dy / dist, dx / dist
        steps = max(8, waves * 3)
        pts = []
        for i in range(steps + 1):
            t = i / float(steps)
            env = math.sin(math.pi * t)
            off = math.sin(2 * math.pi * waves * t) * amplitude * env
            pts.append((p1[0] + dx * t + nx * off, p1[1] + dy * t + ny * off))
        return self.line(eid, pts, role=role, stroke_width=stroke_width, opacity=opacity)

    def math_frac(self, prefix, cx, cy, num, den, *, font_size=22, role=None,
                  return_info=False, _gid=None):
        """Render a clean stacked fraction centered horizontally at cx, bar at cy.

        Supports full math_text() syntax (nested scripts, accents, vector arrows) in both
        numerator and denominator, and computes vertical clearance from actual element bounds
        so subscripts/superscripts never collide with the fraction bar at any font size.
        Returns bar width (float) by default, or a metadata dict when return_info=True.
        """
        r = role or self.default_ink
        gid = _gid if _gid is not None else f'grp-{prefix}'
        num_is_math = self._has_math_markup(num)
        den_is_math = self._has_math_markup(den)
        nw = self.measure_math(num, font_size=font_size) if num_is_math else self._advance_width(num, font_size)
        dw = self.measure_math(den, font_size=font_size) if den_is_math else self._advance_width(den, font_size)
        bw = round(max(nw, dw) + 12.0, 2)
        abs_cy = self._fy + cy

        if num_is_math:
            num_els = self.math_text(
                f'{prefix}-n', 0, 0, num, font_size=font_size, role=r,
                centered_at=cx, group=False, _gid=gid,
            )['elements']
        else:
            el_n = self.text(f'{prefix}-n', 0, 0, num, font_size=font_size, role=r, centered_at=cx)
            el_n['groupIds'] = [gid]
            num_els = [el_n]

        n_max_y = max(bounds(el)[3] for el in num_els)
        num_gap = max(2.5, font_size * 0.10)
        dy_num = (abs_cy - num_gap) - n_max_y
        for el in num_els:
            el['y'] = round(el['y'] + dy_num, 2)

        bar_el = self.line(f'{prefix}-bar', [(cx - bw / 2, cy), (cx + bw / 2, cy)], role=r, stroke_width=1.8)
        bar_el['groupIds'] = [gid]

        if den_is_math:
            den_els = self.math_text(
                f'{prefix}-d', 0, 0, den, font_size=font_size, role=r,
                centered_at=cx, group=False, _gid=gid,
            )['elements']
        else:
            el_d = self.text(f'{prefix}-d', 0, 0, den, font_size=font_size, role=r, centered_at=cx)
            el_d['groupIds'] = [gid]
            den_els = [el_d]

        d_min_y = min(bounds(el)[1] for el in den_els)
        has_den_top = ('^' in den) or any(cmd in den for cmd in ('\\vec{', '\\hat{', '\\dot{', '\\ddot{', '\\bar{')) or any(ch in self._COMBINING_ACCENTS for ch in den)
        den_gap = max(5.5, font_size * 0.22) if has_den_top else max(4.0, font_size * 0.16)
        dy_den = (abs_cy + den_gap) - d_min_y
        for el in den_els:
            el['y'] = round(el['y'] + dy_den, 2)

        if not return_info:
            return bw

        created = num_els + [bar_el] + den_els
        lefts, tops, rights, bots = zip(*(bounds(el) for el in created))
        min_x, min_y, max_x, max_y = min(lefts), min(tops), max(rights), max(bots)
        return {
            'x': round(min_x, 2),
            'y': round(min_y, 2),
            'width': round(max(1.0, max_x - min_x), 2),
            'height': round(max(1.0, max_y - min_y), 2),
            'bar_width': bw,
            'end_lx': round(cx + bw / 2.0, 2),
            'elements': created,
        }

    def math_sum(self, prefix, cx, y, sub_text, *, sup_text=None, font_size=36,
                 sub_size=16, role=None, symbol='∑'):
        """Render a ∑ (or ∏) operator with math-parsed limits, grouped and returning bounds."""
        r = role or self.default_ink
        gid = f'grp-{prefix}'
        created = []
        sym_el = self.text(f'{prefix}-sym', 0, y, symbol, font_size=font_size, role=r, centered_at=cx)
        sym_el['groupIds'] = [gid]
        created.append(sym_el)
        _, sym_top, _, sym_bot = bounds(sym_el)

        if sup_text:
            sup_els = self.math_text(
                f'{prefix}-sup', 0, 0, sup_text, font_size=sub_size, role=r,
                centered_at=cx, group=False, _gid=gid,
            )['elements']
            sup_max_y = max(bounds(el)[3] for el in sup_els)
            dy_sup = (sym_top - 2.0) - sup_max_y
            for el in sup_els:
                el['y'] = round(el['y'] + dy_sup, 2)
            created.extend(sup_els)

        if sub_text:
            sub_els = self.math_text(
                f'{prefix}-sub', 0, 0, sub_text, font_size=sub_size, role=r,
                centered_at=cx, group=False, _gid=gid,
            )['elements']
            sub_min_y = min(bounds(el)[1] for el in sub_els)
            dy_sub = (sym_bot + 2.0) - sub_min_y
            for el in sub_els:
                el['y'] = round(el['y'] + dy_sub, 2)
            created.extend(sub_els)

        lefts, tops, rights, bots = zip(*(bounds(el) for el in created))
        min_x, min_y, max_x, max_y = min(lefts), min(tops), max(rights), max(bots)
        return {
            'x': round(min_x, 2),
            'y': round(min_y, 2),
            'width': round(max(1.0, max_x - min_x), 2),
            'height': round(max(1.0, max_y - min_y), 2),
            'end_lx': round(max_x - self._fx, 2),
            'elements': created,
        }

    def math_int(self, eid, lx, ly, sub_text=None, *, sup_text=None, font_size=42,
                 sub_size=16, role=None, symbol='∫'):
        """Render an integral (∫, ∮, ∬, ∭) with optional right-side math-parsed limits."""
        start = len(self.elements)
        self.text(f'{eid}-sym', lx, ly, symbol, font_size=font_size, role=role)
        sym_adv = self._advance_width(symbol, font_size)
        end = lx + sym_adv
        limit_x = lx + max(sym_adv * 0.82, font_size * 0.78)
        for suffix, limit, y in (('sup', sup_text, ly - sub_size * 0.15),
                                 ('sub', sub_text, ly + font_size * 0.76)):
            if limit:
                info = self.math_text(f'{eid}-{suffix}', limit_x, y, limit, font_size=sub_size, role=role)
                end = max(end, info['end_lx'])
        created = self.elements[start:]
        for el in created:
            el['groupIds'] = [f'grp-{eid}']
        return {'elements': created, 'end_lx': round(end, 2)}

    def line(self, eid, pts, *, role=None, stroke_width=2.0, stroke_style='solid',
             opacity=100, roundness=None):
        x0, y0 = pts[0]
        rel = [[round(px - x0, 2), round(py - y0, 2)] for px, py in pts]
        xs, ys = [p[0] for p in rel], [p[1] for p in rel]
        el = self._base(
            eid, 'line', self._fx + x0, self._fy + y0,
            max(xs) - min(xs), max(ys) - min(ys), self._frame_id,
            points=rel,
            strokeColor=self.color(role or self.default_ink),
            strokeWidth=stroke_width,
            strokeStyle=stroke_style,
            opacity=opacity,
            roundness=roundness,
            lastCommittedPoint=None,
            startBinding=None,
            endBinding=None,
            startArrowhead=None,
            endArrowhead=None,
        )
        self.elements.append(el)
        return el

    def arrow(self, eid, pts, *, role=None, stroke_width=2.2, stroke_style='solid',
              opacity=100, end_head='arrow', start_head=None):
        x0, y0 = pts[0]
        rel = [[round(px - x0, 2), round(py - y0, 2)] for px, py in pts]
        xs, ys = [p[0] for p in rel], [p[1] for p in rel]
        el = self._base(
            eid, 'arrow', self._fx + x0, self._fy + y0,
            max(xs) - min(xs), max(ys) - min(ys), self._frame_id,
            points=rel,
            strokeColor=self.color(role or self.default_ink),
            strokeWidth=stroke_width,
            strokeStyle=stroke_style,
            opacity=opacity,
            roundness={'type': 2} if len(pts) >= 3 else None,
            lastCommittedPoint=None,
            startBinding=None,
            endBinding=None,
            startArrowhead=start_head,
            endArrowhead=end_head,
        )
        self.elements.append(el)
        return el

    def rim_hatch(self, prefix, pts, *, inward_dir, role='blue', length=16,
                  step=11, slant=0.42, stroke_width=1.4, opacity=82, taper=True):
        """Short hand-drawn contour shading ticks along a curved 3D rim.

        Use on top of a clean solid deep base fill for curved 3D surfaces
        (tori, spheres, saddles) instead of full-body uniform hachure wallpaper.
        """
        if len(pts) < 2:
            return []
        # Compute cumulative arc lengths
        segs = []
        total_len = 0.0
        for i in range(len(pts) - 1):
            dx = pts[i + 1][0] - pts[i][0]
            dy = pts[i + 1][1] - pts[i][1]
            d = math.hypot(dx, dy)
            if d > 1e-4:
                segs.append((pts[i], pts[i + 1], dx / d, dy / d, d, total_len))
                total_len += d
        if total_len < step:
            return []

        ix, iy = inward_dir
        in_norm = math.hypot(ix, iy) or 1.0
        ix, iy = ix / in_norm, iy / in_norm

        gid = f'grp-{prefix}'
        created = []
        n_ticks = max(2, int(total_len / step))
        for k in range(n_ticks + 1):
            u = k / n_ticks
            dist = u * total_len
            # Locate segment
            seg = segs[-1]
            for s in segs:
                if s[5] <= dist <= s[5] + s[4] + 1e-6:
                    seg = s
                    break
            p0, p1, tx, ty, d, s0 = seg
            t = max(0.0, min(1.0, (dist - s0) / d))
            x = p0[0] + (p1[0] - p0[0]) * t
            y = p0[1] + (p1[1] - p0[1]) * t
            # Pick normal pointing toward inward_dir
            nx, ny = -ty, tx
            if nx * ix + ny * iy < 0:
                nx, ny = -nx, -ny
            # Blend inward normal + tangent slant
            vx = nx + slant * tx
            vy = ny + slant * ty
            vn = math.hypot(vx, vy) or 1.0
            vx, vy = vx / vn, vy / vn
            scale = (0.45 + 0.55 * math.sin(math.pi * u)) if taper else 1.0
            L = length * scale
            el = self.line(
                f'{prefix}-h{k}',
                [(round(x + nx * 1.5, 2), round(y + ny * 1.5, 2)),
                 (round(x + vx * L, 2), round(y + vy * L, 2))],
                role=role, stroke_width=stroke_width, opacity=opacity,
            )
            el['groupIds'] = [gid]
            created.append(el)
        return created

    def wrap_loop(self, prefix, cx, cy, rx, ry, *, role='pink', angle=0.0,
                  stroke_width=2.1, back_opacity=80, samples=10):
        """Draw a 3D loop wrapping around a tube/surface: solid front arc + dashed back arc."""
        ca, sa = math.cos(angle), math.sin(angle)

        def rot(lx, ly):
            return (round(cx + lx * ca - ly * sa, 2), round(cy + lx * sa + ly * ca, 2))

        front_pts = [rot(rx * math.cos(t), ry * math.sin(t))
                     for t in (-math.pi / 2 + i * math.pi / samples for i in range(samples + 1))]
        back_pts = [rot(rx * math.cos(t), ry * math.sin(t))
                    for t in (math.pi / 2 + i * math.pi / samples for i in range(samples + 1))]
        gid = f'grp-{prefix}'
        e_back = self.line(f'{prefix}-back', back_pts, role=role,
                           stroke_width=round(stroke_width * 0.85, 2),
                           stroke_style='dashed', opacity=back_opacity, roundness={'type': 2})
        e_front = self.line(f'{prefix}-front', front_pts, role=role,
                            stroke_width=stroke_width,
                            stroke_style='solid', opacity=100, roundness={'type': 2})
        e_back['groupIds'] = [gid]
        e_front['groupIds'] = [gid]
        return e_front, e_back

    def axes(self, prefix, ox, oy, x_len, y_len, x_label='', y_label='', *, role=None):
        r = role or ('ink' if self.style == 'light' else 'muted')
        self.arrow(f'{prefix}-y', [(ox, oy + 14), (ox, oy - y_len)], role=r, stroke_width=1.8)
        self.arrow(f'{prefix}-x', [(ox - 14, oy), (ox + x_len, oy)], role=r, stroke_width=1.8)
        if y_label:
            self.text(f'{prefix}-yl', ox - est_text_width(y_label, 18) - 10, oy - y_len - 4,
                      y_label, font_size=18, role=r)
        if x_label:
            self.text(f'{prefix}-xl', ox + x_len + 8, oy - 12, x_label, font_size=18, role=r)

    def page_num(self, idx, total):
        return self.text(
            f'p{idx}-num', self._fw - 86, self._fh - 62, f'{idx} / {total}',
            font_size=15, role='muted',
        )

    def to_dict(self):
        return {
            'type': 'excalidraw',
            'version': 2,
            'source': 'https://excalidraw.com',
            'elements': self.elements,
            'appState': {
                'gridSize': None,
                'viewBackgroundColor': self.bg_color,
            },
            'files': {},
        }

    def to_obsidian_md(self):
        """Serialize scene to Obsidian Excalidraw native .excalidraw.md format (uncompressed JSON).

        Obsidian Excalidraw requires text block IDs (^<id>) to be <= 8 alphanumeric chars;
        any longer or non-alphanumeric element ID is deterministically remapped to an 8-char
        alphanumeric ID across both ## Text Elements and the JSON drawing payload.
        """
        import copy
        import hashlib
        import re

        scene = copy.deepcopy(self.to_dict())
        alphabet = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'

        def make_id8(old_id, used):
            salt = 0
            while True:
                h = hashlib.sha256(f'{old_id}:{salt}'.encode('utf-8')).digest()
                cand = ''.join(alphabet[b % 62] for b in h[:8])
                if cand not in used:
                    used.add(cand)
                    return cand
                salt += 1

        used_ids = {
            el['id'] for el in scene['elements']
            if isinstance(el.get('id'), str) and re.fullmatch(r'[A-Za-z0-9]{8}', el['id'])
        }
        id_map = {}
        for el in scene['elements']:
            eid = el.get('id')
            if isinstance(eid, str) and not re.fullmatch(r'[A-Za-z0-9]{8}', eid):
                id_map[eid] = make_id8(eid, used_ids)

        def remap(val):
            return id_map.get(val, val) if isinstance(val, str) else val

        for el in scene['elements']:
            el['id'] = remap(el.get('id'))
            if el.get('frameId'):
                el['frameId'] = remap(el['frameId'])
            if el.get('containerId'):
                el['containerId'] = remap(el['containerId'])
            if isinstance(el.get('boundElements'), list):
                for b in el['boundElements']:
                    if isinstance(b, dict) and b.get('id'):
                        b['id'] = remap(b['id'])
            for bind_key in ('startBinding', 'endBinding'):
                bind = el.get(bind_key)
                if isinstance(bind, dict) and bind.get('elementId'):
                    bind['elementId'] = remap(bind['elementId'])

        text_lines = []
        for el in scene['elements']:
            if el.get('type') == 'text' and not el.get('isDeleted'):
                raw = el.get('originalText') or el.get('text') or ''
                text_lines.append(f'{raw} ^{el["id"]}')
        text_block = '\n\n'.join(text_lines)
        if text_block:
            text_block += '\n\n'
        return (
            '---\n\n'
            'excalidraw-plugin: parsed\n'
            'tags: [excalidraw]\n\n'
            '---\n'
            '==⚠  Switch to EXCALIDRAW VIEW in the MORE OPTIONS menu of this document. ⚠== '
            "You can decompress Drawing data with the command palette: 'Decompress current Excalidraw file'. "
            "For more info check in plugin settings under 'Saving'\n\n"
            '# Excalidraw Data\n\n'
            '## Text Elements\n'
            f'{text_block}'
            '%%\n'
            '## Drawing\n'
            '```json\n'
            f'{json.dumps(scene, ensure_ascii=False, indent=2)}\n'
            '```\n'
            '%%\n'
        )

    def save(self, path):
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        if p.name.endswith('.excalidraw.md'):
            p.write_text(self.to_obsidian_md(), encoding='utf-8')
        else:
            p.write_text(json.dumps(self.to_dict(), ensure_ascii=False, indent=2), encoding='utf-8')
        return p
