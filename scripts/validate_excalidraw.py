#!/usr/bin/env python3
"""Check Excalidraw scene geometry and estimate text fit without dependencies.

Text width is a conservative character-based estimate, not a font renderer;
check final appearance in Excalidraw with the intended installed fonts.
"""
import argparse
import json
import math
from pathlib import Path
import re
import sys
import unicodedata


def bounds(e):
    x, y = e['x'], e['y']
    w, h = e['width'], e['height']
    if e.get('type') in ('line', 'arrow', 'freedraw') and e.get('points'):
        pts = [(x + p[0], y + p[1]) for p in e['points']]
    else:
        pts = [(x,y), (x+w,y), (x+w,y+h), (x,y+h)]
    angle = e.get('angle', 0)
    if angle:
        # Excalidraw rotates around the bounding box center.
        cx, cy = x + w / 2, y + h / 2
        c, s = math.cos(angle), math.sin(angle)
        pts = [(cx + (a-cx)*c - (b-cy)*s, cy + (a-cx)*s + (b-cy)*c) for a,b in pts]
    return min(a for a,b in pts), min(b for a,b in pts), max(a for a,b in pts), max(b for a,b in pts)


_METRICS_PATH = Path(__file__).resolve().parent / 'vendor' / 'excalifont-metrics.json'
try:
    _EXCALIFONT_METRICS = json.loads(_METRICS_PATH.read_text(encoding='utf-8'))
except OSError:
    _EXCALIFONT_METRICS = {}


def estimated_width(line, size):
    # Use measured bundled Excalifont glyph metrics when available (+4% margin);
    # fall back to character-class heuristics for CJK / unmapped glyphs.
    units = 0.0
    for c in line:
        if unicodedata.combining(c):
            continue
        if c in _EXCALIFONT_METRICS:
            units += _EXCALIFONT_METRICS[c] * 1.04
        elif unicodedata.east_asian_width(c) in 'WF':
            units += 1.0
        elif c in 'MW@%':
            units += 0.9
        elif c in " il.,:!|'":
            units += 0.35
        else:
            units += 0.68
    return units * size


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


def _contrast_ratio(fg_rgb, bg_rgb):
    def lum(rgb):
        def ch(v):
            s = v / 255.0
            return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4
        return 0.2126 * ch(rgb[0]) + 0.7152 * ch(rgb[1]) + 0.0722 * ch(rgb[2])
    l1, l2 = sorted((lum(fg_rgb), lum(bg_rgb)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def _blend_rgb(fg_rgb, bg_rgb, alpha):
    return tuple(f * alpha + b * (1.0 - alpha) for f, b in zip(fg_rgb, bg_rgb))


def _is_filled_shape(e):
    if e.get('type') not in ('line', 'rectangle', 'ellipse'):
        return False
    bg = e.get('backgroundColor')
    if not bg or bg == 'transparent' or _parse_hex(bg) is None:
        return False
    if e.get('opacity', 100) <= 0:
        return False
    if e.get('type') == 'line':
        pts = e.get('points') or []
        if len(pts) < 3 or pts[0] != pts[-1]:
            return False
    return True


_RAW_MATH_RE = re.compile(
    r'(?:[A-Za-zα-ωΑ-Ω∂∇|)]_\{)|'
    r'(?:(?<![A-Za-z0-9_])[A-Za-zα-ωΑ-Ω∂∇|)]_(?:[0-9α-ωΑ-Ω]|[A-Za-z](?![A-Za-z_])))|'
    r'(?:\^\{)|'
    r'(?:\^[A-Za-z0-9α-ωΑ-Ω⊥±-])|'
    r'(?:\\(?:frac|vec|hat|dot|ddot|bar)\{)'
)


def _seg_intersects_rect(x1, y1, x2, y2, rx1, ry1, rx2, ry2):
    """Liang-Barsky segment-vs-AABB intersection check."""
    dx, dy = x2 - x1, y2 - y1
    p = (-dx, dx, -dy, dy)
    q = (x1 - rx1, rx2 - x1, y1 - ry1, ry2 - y1)
    t0, t1 = 0.0, 1.0
    for pi, qi in zip(p, q):
        if abs(pi) < 1e-9:
            if qi < 0:
                return False
        else:
            t = qi / pi
            if pi < 0:
                if t > t1:
                    return False
                if t > t0:
                    t0 = t
            else:
                if t < t0:
                    return False
                if t < t1:
                    t1 = t
    return t0 <= t1


def check(path, frame_size=None):
    issues = []
    warnings = []
    try:
        raw = path.read_text(encoding='utf-8')
        if path.name.endswith('.excalidraw.md'):
            m = re.search(r'```json\s*\n(.*?)\n```', raw, flags=re.DOTALL)
            if m:
                data = json.loads(m.group(1))
            elif '```compressed-json' in raw:
                return [f'{path}: Obsidian compressed-json detected; decompress in Obsidian before validating'], [], 0
            else:
                return [f'{path}: cannot locate ```json drawing block in .excalidraw.md'], [], 0
        else:
            data = json.loads(raw)
    except (OSError, ValueError) as exc:
        return [f'{path}: cannot read JSON: {exc}'], [], 0
    if data.get('type') == 'excalidrawlib':
        groups = [item.get('elements', []) for item in data.get('libraryItems', [])]
    elif data.get('type') == 'excalidraw':
        groups = [data.get('elements', [])]
    else:
        return [f'{path}: unsupported document type'], [], 0
    count = 0
    canvas_bg_hex = (data.get('appState') or {}).get('viewBackgroundColor') or '#ffffff'
    canvas_bg_rgb = _parse_hex(canvas_bg_hex) or (255, 255, 255)
    for elements in groups:
        ids = set()
        frames = {e.get('id'): e for e in elements if e.get('type') in ('frame', 'magicframe') and not e.get('isDeleted')}
        frame_content_boxes = {fid: [] for fid in frames}
        frame_top_texts = {fid: [] for fid in frames}
        filled_shapes = []
        open_strokes = []
        text_items = []
        for idx, e in enumerate(elements):
            if e.get('isDeleted'): continue
            count += 1
            eid = e.get('id', '<missing>'); prefix = f'{path}: {eid}'
            if eid in ids: issues.append(f'{prefix}: duplicate id')
            ids.add(eid)
            if not all(isinstance(e.get(k), (int,float)) and math.isfinite(e[k]) for k in ('x','y','width','height')):
                issues.append(f'{prefix}: invalid coordinates or dimensions'); continue
            if e['width'] < 0 or e['height'] < 0:
                issues.append(f'{prefix}: negative dimensions')
            if e.get('type') in ('frame', 'magicframe'):
                if e['width'] <= 0 or e['height'] <= 0:
                    issues.append(f'{prefix}: frame dimensions must be positive')
                elif frame_size and (e['width'], e['height']) != frame_size:
                    issues.append(f'{prefix}: frame is not {frame_size[0]}×{frame_size[1]}')
            points = e.get('points')
            if points is not None and (not isinstance(points, list) or any(not isinstance(p, list) or len(p) != 2 or any(not isinstance(v, (int, float)) or not math.isfinite(v) for v in p) for p in points)):
                issues.append(f'{prefix}: invalid path coordinates'); continue
            eb = None
            try:
                eb = bounds(e)
            except (TypeError, ValueError, IndexError):
                eb = None
            fid = e.get('frameId')
            if fid:
                if fid not in frames: issues.append(f'{prefix}: missing frame {fid}')
                else:
                    if eb is None:
                        issues.append(f'{prefix}: malformed points')
                    else:
                        a,b,c,d = eb; fa,fb,fc,fd = bounds(frames[fid])
                        if a < fa-0.01 or b < fb-0.01 or c > fc+0.01 or d > fd+0.01:
                            issues.append(f'{prefix}: extends beyond frame {fid}: ({a:.1f}, {b:.1f})–({c:.1f}, {d:.1f})')
                        else:
                            fw, fh = fc - fa, fd - fb
                            is_bg = (c - a) >= 0.92 * fw and (d - b) >= 0.92 * fh
                            is_page_num = (
                                e.get('type') == 'text'
                                and bool(re.fullmatch(r'\s*\d+\s*/\s*\d+\s*', e.get('text', '')))
                                and (d - fb) >= 0.85 * fh
                            )
                            if not is_bg and not is_page_num:
                                frame_content_boxes[fid].append((a - fa, b - fb, c - fa, d - fb))
                                if e.get('type') == 'text' and (b - fb) < 140:
                                    frame_top_texts[fid].append((b - fb, a - fa, e.get('fontSize', 0), e.get('strokeColor', '')))
            if eb is not None and _is_filled_shape(e):
                filled_shapes.append((idx, e, eb))
            elif eb is not None and e.get('type') in ('arrow', 'line') and e.get('points'):
                pts = e['points']
                is_closed = e.get('type') == 'line' and len(pts) >= 3 and pts[0] == pts[-1]
                if not is_closed and len(pts) >= 2:
                    abs_pts = [(e['x'] + p[0], e['y'] + p[1]) for p in pts]
                    open_strokes.append((e, abs_pts))
            if e.get('type') == 'text':
                size=e.get('fontSize',0); lines=e.get('text','').split('\n'); lh=e.get('lineHeight',1.25)
                if not isinstance(size,(int,float)) or size <= 0 or not isinstance(lh,(int,float)) or lh <= 0:
                    issues.append(f'{prefix}: invalid font size or line height'); continue
                raw_txt = e.get('text', '')
                if _RAW_MATH_RE.search(raw_txt):
                    warnings.append(
                        f'{prefix}: raw ASCII math subscript/superscript in "{raw_txt[:36]}"; '
                        f'use BoardBuilder.math_text() for true positioned sub/superscripts'
                    )
                if '\u20d7' in raw_txt:
                    warnings.append(
                        f'{prefix}: raw combining vector arrow U+20D7 in "{raw_txt[:36]}"; '
                        f'render via BoardBuilder.math_text() (e.g. \\vec{{E}} or E⃗) for crisp arrows'
                    )
                if eb is not None:
                    text_items.append((idx, e, eb))
                required_h=len(lines)*size*lh
                required_w=max((estimated_width(line,size) for line in lines),default=0)
                if required_h > e['height']+1: issues.append(f'{prefix}: text height {e["height"]:.1f} < estimated {required_h:.1f}')
                if required_w > e['width']+1:
                    message = f'{prefix}: text width {e["width"]:.1f} < estimated {required_w:.1f}'
                    if e.get('autoResize') is True and e['width'] > 0:
                        warnings.append(f'{message} (autosized; inspect rendering)')
                    else:
                        issues.append(message)
        # Check text contrast against overlapping filled shapes & z-order occlusion
        for t_idx, te, tb in text_items:
            fg_hex = te.get('strokeColor')
            fg_rgb = _parse_hex(fg_hex)
            if fg_rgb is None:
                continue
            tx1, ty1, tx2, ty2 = tb
            tcx, tcy = (tx1 + tx2) / 2.0, (ty1 + ty2) / 2.0
            eff_bg = canvas_bg_rgb
            top_bg_info = None
            for s_idx, se, sb in filled_shapes:
                if se.get('frameId') != te.get('frameId'):
                    continue
                sx1, sy1, sx2, sy2 = sb
                if not (sx1 <= tcx <= sx2 and sy1 <= tcy <= sy2):
                    continue
                alpha = max(0.0, min(1.0, se.get('opacity', 100) / 100.0))
                s_rgb = _parse_hex(se.get('backgroundColor'))
                if s_rgb is None:
                    continue
                if s_idx < t_idx:
                    eff_bg = _blend_rgb(s_rgb, eff_bg, alpha)
                    if alpha >= 0.4:
                        top_bg_info = (se.get('id', '<shape>'), se.get('backgroundColor'))
                elif alpha >= 0.5:
                    warnings.append(
                        f'{path}: {te.get("id")}: filled shape {se.get("id")} sits above text in z-order and may obscure it'
                    )
            if top_bg_info is not None:
                cr = _contrast_ratio(fg_rgb, eff_bg)
                if cr < 4.5:
                    issues.append(
                        f'{path}: {te.get("id")}: low text contrast ({cr:.2f} < 4.5) for {fg_hex} '
                        f'on {top_bg_info[0]} ({top_bg_info[1]}); use dark ink on light highlights'
                    )
        # Check text-to-text overlaps within the same frame (skip elements sharing an intentional group, e.g. math_text sub/sup)
        for i in range(len(text_items)):
            _, t1, (a1, b1, c1, d1) = text_items[i]
            g1 = set(t1.get('groupIds') or [])
            for j in range(i + 1, len(text_items)):
                _, t2, (a2, b2, c2, d2) = text_items[j]
                if t1.get('frameId') != t2.get('frameId'):
                    continue
                if g1 and g1.intersection(t2.get('groupIds') or []):
                    continue
                ow = min(c1, c2) - max(a1, a2)
                oh = min(d1, d2) - max(b1, b2)
                if ow > 8 and oh > 8:
                    warnings.append(
                        f'{path}: text overlap between {t1.get("id")} and {t2.get("id")} '
                        f'({ow:.0f}×{oh:.0f}px)'
                    )
        # Check open arrows/lines crossing through text interiors
        for se, abs_pts in open_strokes:
            sfid = se.get('frameId')
            for _, te, (tx1, ty1, tx2, ty2) in text_items:
                if te.get('frameId') != sfid:
                    continue
                pad_y = max(3.0, (ty2 - ty1) * 0.22)
                pad_x = max(2.0, min(6.0, (tx2 - tx1) * 0.08))
                if tx2 - tx1 <= 2 * pad_x or ty2 - ty1 <= 2 * pad_y:
                    continue
                rx1, ry1, rx2, ry2 = tx1 + pad_x, ty1 + pad_y, tx2 - pad_x, ty2 - pad_y
                for k in range(len(abs_pts) - 1):
                    if _seg_intersects_rect(
                        abs_pts[k][0], abs_pts[k][1],
                        abs_pts[k + 1][0], abs_pts[k + 1][1],
                        rx1, ry1, rx2, ry2,
                    ):
                        warnings.append(
                            f'{path}: stroke {se.get("id")} crosses text {te.get("id")}; '
                            f'adjust arrow path or label position'
                        )
                        break
        # Check for decorative underline directly beneath a large top-band title
        for se, abs_pts in open_strokes:
            if se.get('type') != 'line' or len(abs_pts) > 3:
                continue
            ys_s = [p[1] for p in abs_pts]
            xs_s = [p[0] for p in abs_pts]
            if max(ys_s) - min(ys_s) > 10:
                continue
            lw = max(xs_s) - min(xs_s)
            ly_avg = sum(ys_s) / len(ys_s)
            sfid = se.get('frameId')
            fy_base = frames[sfid]['y'] if sfid in frames else 0.0
            for _, te, (tx1, ty1, tx2, ty2) in text_items:
                if te.get('frameId') != sfid or te.get('fontSize', 0) < 26:
                    continue
                if (ty1 - fy_base) < 120 and 0 <= (ly_avg - ty2) <= 18 and lw >= 0.65 * (tx2 - tx1):
                    if min(xs_s) <= tx1 + 25 and max(xs_s) >= tx2 - 25:
                        warnings.append(
                            f'{path}: {se.get("id")}: decorative underline directly beneath top title {te.get("id")}; '
                            f'neither reference style puts automatic underlines under main titles'
                        )
                        break
        # Check multi-frame PPT headline-template monotony
        large_frames = [fid for fid, fr in frames.items() if fr['width'] >= 800 and fr['height'] >= 500]
        if len(large_frames) >= 3:
            openers = []
            for fid in large_frames:
                tops = sorted(frame_top_texts.get(fid) or [], key=lambda item: item[0])
                if tops:
                    openers.append(tops[0])
            if len(openers) == len(large_frames):
                ys = [o[0] for o in openers]
                xs = [o[1] for o in openers]
                sizes = [o[2] for o in openers]
                cols = {o[3] for o in openers}
                if (max(ys) - min(ys) <= 25 and max(xs) - min(xs) <= 25
                        and min(sizes) >= 24 and len(cols) == 1):
                    warnings.append(
                        f'{path}: all {len(large_frames)} frames open with an identical headline band '
                        f'(PPT title-template habit); in continuous multi-page notes, only Page 1 needs a topic '
                        f'title (centered or left-aligned) — later pages can open directly with a formula, '
                        f'question, diagram, or derivation'
                    )
        for fid, boxes in frame_content_boxes.items():
            fr = frames[fid]
            fw, fh = fr['width'], fr['height']
            if not boxes or fw < 800 or fh < 500:
                continue
            left = min(b[0] for b in boxes)
            top = min(b[1] for b in boxes)
            right = fw - max(b[2] for b in boxes)
            bottom = fh - max(b[3] for b in boxes)
            fname = fr.get('name') or fid
            if top < 48:
                warnings.append(f'{path}: frame "{fname}": top margin {top:.0f}px is tight (< 48px; keep >= 56px)')
            if bottom < 48:
                warnings.append(f'{path}: frame "{fname}": bottom margin {bottom:.0f}px is tight (< 48px; keep >= 56px)')
            if abs(top - bottom) > 65 and (top < 60 or bottom < 60):
                warnings.append(f'{path}: frame "{fname}": vertical margins lopsided (top={top:.0f}px, bottom={bottom:.0f}px)')
            if abs(left - right) > 85 and (left < 110 or right < 110):
                warnings.append(f'{path}: frame "{fname}": horizontal margins lopsided (left={left:.0f}px, right={right:.0f}px)')
    return issues, warnings, count


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('files', nargs='+', type=Path, help='One or more .excalidraw or uncompressed .excalidraw.md files')
    parser.add_argument('--frame-size', nargs=2, type=int, metavar=('WIDTH', 'HEIGHT'),
                        help='require each frame to have this size (default: any positive size)')
    args=parser.parse_args(); all_issues=[]
    if args.frame_size and any(n <= 0 for n in args.frame_size):
        parser.error('--frame-size requires positive dimensions')
    for path in args.files:
        issues,warnings,count=check(path, tuple(args.frame_size) if args.frame_size else None); all_issues.extend(issues)
        print(f'{path}: {count} elements, {len(issues)} issue(s), {len(warnings)} warning(s)')
        for issue in issues: print('  ERROR:',issue)
        for warning in warnings: print('  WARN:',warning)
    print('Text widths are estimates; inspect with the actual Excalidraw fonts.')
    return bool(all_issues)

if __name__ == '__main__': sys.exit(main())
