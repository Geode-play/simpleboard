#!/usr/bin/env python3
"""Unit tests for Simpleboard primitives and validator quality gates."""
import json
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch
from urllib.parse import unquote, urlsplit

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))

import board_primitives as bp
import dark_chalk
import export_deck
import light_ink
import validate_excalidraw as ve


class SimpleboardGuardTests(unittest.TestCase):
    def test_light_ink_blocks_low_contrast_and_allows_high_contrast(self):
        tb = {'x': 100, 'y': 100, 'width': 120, 'height': 30, 'fontSize': 22,
              'strokeColor': light_ink.color('red')}
        for style in ('B', 'D', 'E'):
            with self.assertRaises(ValueError):
                light_ink.marker_behind_text('m', tb, 'pink', style=style)
        good_ink = dict(tb, strokeColor=light_ink.color('ink'))
        self.assertEqual(len(light_ink.marker_behind_text('m', good_ink, 'pink', style='B')), 1)
        good_blue = dict(tb, strokeColor=light_ink.color('blue'))
        self.assertEqual(len(light_ink.marker_behind_text('m', good_blue, 'highlight_blue', style='B')), 1)

    def test_dark_chalk_primitives(self):
        self.assertEqual(dark_chalk.color('board'), '#272727')
        with self.assertRaises(ValueError):
            dark_chalk.color('nonexistent')
        wash, outline = dark_chalk.wash_box('b1', 10, 20, 200, 60, 'yellow')
        self.assertEqual(wash['backgroundColor'], dark_chalk.color('yellow'))
        self.assertEqual(outline['strokeColor'], dark_chalk.color('yellow'))
        self.assertEqual(outline['backgroundColor'], 'transparent')

    def test_board_builder_light_and_dark_produce_clean_scenes(self):
        with tempfile.TemporaryDirectory() as td:
            for style, hl_role in (('light', 'green'), ('dark', 'yellow')):
                b = bp.BoardBuilder(style=style)
                b.add_frame('f1', 0, 0, 'Test Frame')
                b.text('t1', 0, 72, '居中标题测试', font_size=28, centered_at=640)
                b.highlighted_text('h1', 140, 240, '高对比度重点短语', hl_role, seed=7)
                b.math_text('m1', 140, 300, '|P_θ(E)|_δ = δ^{-1}')
                b.curly_brace('cb1', (140, 342), (320, 342), orientation='down')
                b.rect('rt1', 560, 220, 90, 24, angle=-0.6)
                b.focus_box('box1', 140, 376, 360, 64)
                b.axes('ax', 720, 480, 340, 200, 'x', 'y')
                b.text('foot', 140, 600, '底部自然落笔', font_size=20)
                out = b.save(Path(td) / f'{style}.excalidraw')
                issues, warnings, count = ve.check(out, (1280, 720))
                self.assertEqual(issues, [], f'{style} issues: {issues}')
                self.assertEqual(warnings, [], f'{style} warnings: {warnings}')
                self.assertGreater(count, 8)

    def test_validator_catches_contrast_overlap_crossing_and_ppt_monotony(self):
        b = bp.BoardBuilder(style='light')
        for i in range(3):
            b.add_frame(f'f{i}', i * 1400, 0, f'P{i + 1}')
            b.text(f'head{i}', 110, 64, f'第{i + 1}页固定标题', font_size=28, role='red')
            b.text(f'bot{i}', 110, 600, '底部文字占位保持边距均衡', font_size=20)
        # Switch back to frame 0 to inject 3 deliberate bugs
        b._frame_id, b._fx, b._fy = 'f0', 0.0, 0.0
        # 1) Text-to-text overlap
        b.text('ov1', 200, 260, '重叠文字甲', font_size=22)
        b.text('ov2', 220, 268, '重叠文字乙', font_size=22)
        # 2) Arrow crossing straight through text interior
        b.text('cross-t', 600, 260, '被箭头穿过的文字', font_size=22)
        b.arrow('cross-a', [(640, 220), (680, 330)], role='red')
        # 3) Low-contrast red text on pink fill
        b.elements.append(b._base(
            'pink-bg', 'rectangle', 200, 400, 220, 42, 'f0',
            strokeColor='transparent', backgroundColor=light_ink.color('pink'), opacity=100,
        ))
        b.text('red-on-pink', 210, 408, '红字叠粉底看不清', font_size=20, role='red')

        # 4) Decorative underline directly beneath a top title
        b.underline('bad-ul', b.elements[1], 'magenta')
        # 5) Raw ASCII math subscript leak
        b.text('raw-math', 600, 400, 'f_E(0) = 0', font_size=22)

        with tempfile.TemporaryDirectory() as td:
            out = b.save(Path(td) / 'bad.excalidraw')
            issues, warnings, _ = ve.check(out, (1280, 720))
            self.assertTrue(any('low text contrast' in x for x in issues), issues)
            self.assertTrue(any('text overlap between ov1 and ov2' in x for x in warnings), warnings)
            self.assertTrue(any('stroke cross-a crosses text cross-t' in x for x in warnings), warnings)
            self.assertTrue(any('identical headline band' in x for x in warnings), warnings)
            self.assertTrue(any('decorative underline directly beneath top title' in x for x in warnings), warnings)
            self.assertTrue(any('raw ASCII math subscript/superscript' in x for x in warnings), warnings)

    def test_math_text_extended_metrics_and_stacked_scripts(self):
        # Blackboard-bold & norm metrics prevent superscript collisions
        self.assertGreaterEqual(bp.EXCALIFONT_METRICS.get('ℝ', 0), 0.9)
        self.assertGreaterEqual(bp.EXCALIFONT_METRICS.get('‖', 0), 0.9)
        self.assertIn('<', bp.EXCALIFONT_METRICS)
        self.assertIn('>', bp.EXCALIFONT_METRICS)
        b = bp.BoardBuilder(style='dark')
        b.add_frame('f1', 0, 0, 'Math')
        info = b.math_text('m', 100, 200, '|A|_δ^{1+ε}', font_size=24)
        els = {el['text']: el for el in info['elements']}
        self.assertIn('δ', els)
        self.assertIn('1+ε', els)
        # Subscript and superscript are stacked vertically near the same x
        self.assertLess(abs(els['δ']['x'] - els['1+ε']['x']), 6.0)
        self.assertGreater(els['δ']['y'], els['1+ε']['y'])

    def test_dark_3d_rim_hatch_and_wrap_loop(self):
        b = bp.BoardBuilder(style='dark')
        b.add_frame('f1', 0, 0, 'Torus')
        ticks = b.rim_hatch('rh', [(100, 100), (160, 95), (220, 110)], inward_dir=(0, 1), step=15)
        self.assertGreaterEqual(len(ticks), 6)
        front, back = b.wrap_loop('wl', 160, 200, 12, 20, role='pink')
        self.assertEqual(front['strokeStyle'], 'solid')
        self.assertEqual(back['strokeStyle'], 'dashed')

    def test_obsidian_excalidraw_md_roundtrip(self):
        import re
        with tempfile.TemporaryDirectory() as td:
            b = bp.BoardBuilder(style='light')
            b.use_free_canvas()
            b.text('very_long_custom_title_id', 0, 64, 'Obsidian 原生格式测试', font_size=28, centered_at=640)
            b.highlighted_text('another_long_hl_id', 180, 160, '无需转换直接打开', 'green', seed=3)
            b.math_text('p1_long_math_id', 180, 240, 'Z_{max} = 3x_1 + 2x_2', font_size=22)
            out = b.save(Path(td) / 'demo.excalidraw.md')
            raw = out.read_text(encoding='utf-8')
            self.assertIn('excalidraw-plugin: parsed', raw)
            self.assertIn('%%\n## Drawing\n```json', raw)
            m = re.search(r'## Text Elements\n(.*?)\n%%\n## Drawing', raw, re.S)
            self.assertIsNotNone(m)
            block_ids = [ln.rsplit('^', 1)[-1].strip() for ln in m.group(1).splitlines() if '^' in ln]
            self.assertGreaterEqual(len(block_ids), 5)
            for bid in block_ids:
                self.assertRegex(bid, r'^[A-Za-z0-9]{8}$', f'invalid Obsidian block ID: {bid}')
            issues, warnings, count = ve.check(out)
            self.assertEqual(issues, [], issues)
            self.assertEqual(warnings, [], warnings)
            self.assertGreaterEqual(count, 6)

    def test_math_text_centered_and_math_frac_with_subscripts(self):
        with tempfile.TemporaryDirectory() as td:
            b = bp.BoardBuilder(style='dark')
            b.add_frame('f1', 0, 0, 'Doppler')
            info = b.math_text('m-ctr', 0, 72, 'v_s  与  f_0  的关系', font_size=26, centered_at=640)
            cx_actual = info['x'] + info['width'] / 2.0
            self.assertAlmostEqual(cx_actual, 640.0, delta=6.0)
            bw = b.math_frac('fr1', 640, 260, 'v', 'v + v_s', font_size=24)
            self.assertGreater(bw, 70.0)
            b.text('foot', 0, 600, '底部留白均衡验证', font_size=20, centered_at=640)
            out = b.save(Path(td) / 'frac.excalidraw')
            issues, warnings, _ = ve.check(out, (1280, 720))
            self.assertEqual(issues, [], issues)
            self.assertEqual(warnings, [], warnings)

    def test_inline_line_preserves_spacing_and_paints_ink_over_all_markers(self):
        b = bp.BoardBuilder(style='light')
        b.add_frame('f1', 1400, 100, 'Inline')
        info = b.inline_line('row', 90, 120, [
            'See ', {'text': ' the trend', 'highlight_role': 'yellow'},
            {'text': ', then compare.', 'role': 'blue'}, '  ',
        ], font_size=24)
        marker, first, marked, last = info['elements']
        self.assertNotEqual(marker['type'], 'text')
        self.assertEqual([el['text'] for el in (first, marked, last)],
                         ['See', 'the trend', ', then compare.'])
        self.assertAlmostEqual(marked['x'], 1490 + b._advance_width('See  ', 24), places=2)
        self.assertAlmostEqual(info['end_lx'], 90 + b._advance_width('See  the trend, then compare.  ', 24),
                               places=2)
        self.assertEqual(last['strokeColor'], b.color('blue'))
        self.assertTrue(all(el['frameId'] == 'f1' for el in info['elements']))
        ctr = b.inline_line('ctr', 0, 200, ['Hello ', {'text': 'world', 'role': 'red'}],
                            font_size=22, centered_at=640)
        first_x = ctr['elements'][0]['x'] - 1400
        self.assertAlmostEqual((first_x + ctr['end_lx']) / 2.0, 640.0, delta=1.5)
        original = b.to_dict()['elements'][:]
        with self.assertRaises(ValueError):
            b.inline_line('bad', 90, 160, ['First ', 'second\nline'])
        self.assertEqual(b.elements, original)

    def test_box_around_fits_rotated_and_negative_direction_elements(self):
        b = bp.BoardBuilder(style='dark')
        b.add_frame('f1', 1400, 100, 'Box')
        shape = b.rect('rect', 150, 200, 40, 20, angle=bp.math.pi / 2)
        line = b.line('line', [(270, 230), (230, 210)])
        outline = b.box_around('focus', [shape, line], pad=10, role='blue')
        self.assertEqual((outline['x'], outline['y'], outline['width'], outline['height']),
                         (1550, 280, 130, 60))
        self.assertEqual([el['id'] for el in b.elements],
                         ['f1', 'focus-wash', 'focus', 'rect', 'line'])
        b.use_free_canvas()
        with self.assertRaises(ValueError):
            b.box_around('wrong-frame', [shape])

    def test_math_integral_places_optional_limits_and_reserves_width(self):
        b = bp.BoardBuilder(style='dark')
        b.add_frame('f1', 1400, 100, 'Integral')
        info = b.math_int('int', 100, 200, '0', sup_text='T_0')
        by_text = {el['text']: el for el in info['elements']}
        self.assertEqual([el['text'] for el in info['elements']], ['∫', 'T', '0', '0'])
        self.assertLess(by_text['T']['y'], by_text['∫']['y'])
        self.assertGreater(by_text['0']['y'], by_text['∫']['y'])
        self.assertGreater(info['end_lx'], 100 + 42)
        self.assertTrue(all(el['groupIds'] == ['grp-int'] for el in info['elements']))
        bare = b.math_int('bare', 400, 200)
        self.assertEqual([el['text'] for el in bare['elements']], ['∫'])
        closed = b.math_int('loop', 520, 200, 'C', symbol='∮')
        self.assertEqual(closed['elements'][0]['text'], '∮')

    def test_nested_scripts_accents_inline_frac_and_dark_highlighted_math(self):
        self.assertEqual(bp.EXCALIFONT_METRICS.get('ℏ'), 1)
        self.assertEqual(bp.EXCALIFONT_METRICS.get('∮'), 1)
        self.assertEqual(bp.EXCALIFONT_METRICS.get('ℒ'), 1)
        with tempfile.TemporaryDirectory() as td:
            b = bp.BoardBuilder(style='dark')
            b.add_frame('f1', 0, 0, 'MathPhysics')
            # 1) Dark highlighted_math sets highlight color + chalk underline
            hm = b.highlighted_math('hm', 140, 64, 'e^{iπ} + 1 = 0', 'yellow', font_size=24)
            self.assertTrue(any(el['type'] == 'line' for el in hm['elements']))
            self.assertTrue(all(el['strokeColor'] == b.color('yellow') for el in hm['elements']))
            # 2) Nested scripts & balanced braces produce zero leaked ASCII _ / ^ / }
            for idx, expr in enumerate(('e^{-x^2}', 'e^{-E_i / (k_B T)}', '‖f‖_{L^2(ℝ^n)}', 'a_{i_{k}}')):
                info = b.math_text(f'ns{idx}', 140, 140 + idx * 52, expr, font_size=22)
                texts = [el['text'] for el in info['elements'] if el['type'] == 'text']
                self.assertTrue(all(ch not in t for t in texts for ch in ('_', '^', '{', '}')), texts)
            # 3) Physics vector arrows (both \vec{E} and Unicode E⃗) strip U+20D7 and draw strokes
            vec = b.math_text('mv', 140, 360, r'∇ × B⃗ = μ_0 \vec{J} + μ_0 ε_0 \frac{∂\vec{E}}{∂t}', font_size=22)
            self.assertTrue(all('\u20d7' not in el.get('text', '') for el in vec['elements']))
            self.assertGreaterEqual(sum(1 for el in vec['elements'] if el['type'] == 'line'), 5)
            # 4) math_frac maintains strictly positive bar clearance even at large font sizes with den superscript
            fi = b.math_frac('fr-big', 1020, 220, 'm_1 m_2', 'r^2 + x_0^2', font_size=32, return_info=True)
            bar_y = [el['y'] for el in fi['elements'] if el['id'] == 'fr-big-bar'][0]
            num_bot = max(ve.bounds(el)[3] for el in fi['elements'] if el['id'].startswith('fr-big-n'))
            den_top = min(ve.bounds(el)[1] for el in fi['elements'] if el['id'].startswith('fr-big-d'))
            self.assertGreater(bar_y - num_bot, 2.0)
            self.assertGreater(den_top - bar_y, 4.0)
            b.box_around('fr-box', fi['elements'], pad=10, role='blue')
            # 5) math_sum parses scripts inside limits cleanly
            sm = b.math_sum('ms', 1020, 440, 'k_1=0', sup_text='2^n', font_size=34, sub_size=15)
            sm_texts = [el['text'] for el in sm['elements'] if el['type'] == 'text']
            self.assertTrue(all('_' not in t and '^' not in t for t in sm_texts), sm_texts)
            b.text('foot', 140, 620, '底部留白均衡验证', font_size=20)
            out = b.save(Path(td) / 'mp.excalidraw')
            issues, warnings, _ = ve.check(out, (1280, 720))
            self.assertEqual(issues, [], issues)
            self.assertEqual(warnings, [], warnings)

    def test_validator_physics_raw_math_and_snake_case_precision(self):
        with tempfile.TemporaryDirectory() as td:
            b = bp.BoardBuilder(style='dark')
            b.use_free_canvas()
            for idx, txt in enumerate(('μ_0 J', 'Φ_B', 'g_{μν}', 'Z_{max}', 'E⃗ = 0', 'snake_case_name')):
                b.text(f't{idx}', 80, 80 + idx * 50, txt, font_size=20)
            out = b.save(Path(td) / 'val.excalidraw')
            _, warnings, _ = ve.check(out)
            warn_str = '\n'.join(warnings)
            for tid in ('t0', 't1', 't2', 't3'):
                self.assertIn(f'{tid}: raw ASCII math', warn_str)
            self.assertIn('t4: raw combining vector arrow', warn_str)
            self.assertNotIn('t5:', warn_str)


class SimpleboardExportTests(unittest.TestCase):
    def test_render_page_keeps_board_text_as_data_and_retains_chrome_isolation(self):
        class SlideData(HTMLParser):
            raw = None

            def handle_starttag(self, tag, attrs):
                if tag == 'script' and dict(attrs).get('id') == 'slide-data':
                    self.raw = ''

            def handle_data(self, data):
                if self.raw == '':
                    self.raw = data

        board = bp.BoardBuilder(style='light')
        board.text('label', 80, 80, '2 < 3, and x > y')
        scene = board.to_dict()

        def inspect_browser_args(cmd, **_):
            self.assertNotIn('--no-sandbox', cmd)
            self.assertNotIn('--allow-file-access-from-files', cmd)
            html = Path(unquote(urlsplit(cmd[-1]).path)).read_text(encoding='utf-8')
            parser = SlideData()
            parser.feed(html)
            self.assertEqual(json.loads(parser.raw)['scene'], scene)
            self.assertNotIn('<', parser.raw)
            self.assertIn("default-src 'none'", html)
            self.assertIn('img-src data:; font-src data:', html)
            screenshot_arg = next(arg for arg in cmd if arg.startswith('--screenshot='))
            Path(screenshot_arg.split('=', 1)[1]).touch()
            return subprocess.CompletedProcess(cmd, 0, stderr='')

        with tempfile.TemporaryDirectory() as td, \
                patch.object(export_deck, 'build_font_faces_css', return_value=('', 'sans-serif')), \
                patch.object(export_deck.subprocess, 'run', side_effect=inspect_browser_args):
            export_deck.render_slides_to_pngs(scene, export_deck.collect_slides(scene), 'chrome', Path(td))

    def test_pptx_centers_pages_with_different_aspect_ratios(self):
        try:
            from PIL import Image
            from pptx import Presentation
        except ImportError:
            self.skipTest('PPTX and Pillow dependencies are needed for this export test')

        with tempfile.TemporaryDirectory() as td:
            directory = Path(td)
            rendered = []
            for idx, size in enumerate(((160, 90), (90, 160), (200, 70))):
                path = directory / f'{idx}.png'
                Image.new('RGB', size).save(path)
                rendered.append(({'w': size[0], 'h': size[1]}, path))
            output = directory / 'mixed.pptx'
            export_deck.export_pptx(rendered, output)
            deck = Presentation(output)
            self.assertEqual(len(deck.slides), len(rendered))
            for slide, (page, _) in zip(deck.slides, rendered):
                picture = slide.shapes[0]
                self.assertAlmostEqual(picture.width / picture.height, page['w'] / page['h'], places=5)
                self.assertTrue(picture.width <= deck.slide_width and picture.height <= deck.slide_height)
                self.assertLessEqual(abs(2 * picture.left + picture.width - deck.slide_width), 1)
                self.assertLessEqual(abs(2 * picture.top + picture.height - deck.slide_height), 1)

    def test_frames_without_attached_content_do_not_silently_export_blank(self):
        board = bp.BoardBuilder(style='light')
        board.add_frame('frame', 0, 0, 'Slide')
        board.use_free_canvas()
        board.text('label', 80, 80, 'A visible label')
        with self.assertRaisesRegex(ValueError, 'no drawing elements belong to them'):
            export_deck.collect_slides(board.to_dict())

    def test_missing_dependencies_fail_before_rendering(self):
        sample = SCRIPTS_DIR.parent / 'examples' / '02-english-articles-light.excalidraw'
        with tempfile.TemporaryDirectory() as tmp:
            output_dir = Path(tmp) / 'output'
            for format_name, package in (('pptx', 'python-pptx'), ('pdf', 'Pillow')):
                with self.subTest(format=format_name):
                    result = subprocess.run(
                        [sys.executable, '-S', str(SCRIPTS_DIR / 'export_deck.py'),
                         str(sample), '--formats', format_name, '--out-dir', str(output_dir),
                         '--browser', str(Path(tmp) / 'missing-browser')],
                        capture_output=True, text=True, timeout=10,
                    )
                    self.assertEqual(result.returncode, 2)
                    self.assertIn(f'{format_name.upper()} export requires {package}', result.stderr)
                    self.assertFalse(output_dir.exists())

    def test_custom_font_css_and_missing_font_validation(self):
        with tempfile.TemporaryDirectory() as td:
            fake_otf = Path(td) / 'MyHand.otf'
            fake_otf.write_bytes(b'OTTO-fake')
            css, fam = export_deck.build_font_faces_css(str(fake_otf))
            self.assertIn("font-family: 'CustomHand'", css)
            self.assertIn("format('opentype')", css)
            self.assertTrue(fam.startswith("'CustomHand', 'Excalifont'"))
            with self.assertRaises(FileNotFoundError):
                export_deck.build_font_faces_css(str(Path(td) / 'does-not-exist.ttf'))


if __name__ == '__main__':
    unittest.main()
