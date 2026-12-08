#!/usr/bin/env python3
"""Export an Excalidraw canvas (single or multi-frame) into:
  - Standard multi-page .pptx (PowerPoint / Keynote / WPS)
  - Standard multi-page .pdf
  - High-resolution 2x Retina slide PNGs

Uses genuine Excalidraw typography (Excalifont + Xiaolai CJK fallback) and
Rough.js hand-drawn rendering inside headless Chrome/Edge so exported slides
match Excalidraw's authentic look.

Usage:
  python3 scripts/export_deck.py board.excalidraw
  python3 scripts/export_deck.py board.excalidraw --formats pptx pdf
  python3 scripts/export_deck.py board.excalidraw --single-png preview.png
  python3 scripts/export_deck.py board.excalidraw --font longcang
  python3 scripts/export_deck.py board.excalidraw --font /path/to/your-font.ttf
"""
import argparse
import base64
import importlib
import json
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
VENDOR_DIR = SCRIPT_DIR / "vendor"
FONT_CACHE_DIR = SCRIPT_DIR / ".font-cache"

XIAOLAI_URL = "https://github.com/lxgw/kose-font/releases/download/v3.126/Xiaolai-Regular.ttf"
XIAOLAI_PATH = FONT_CACHE_DIR / "Xiaolai-Regular.ttf"
LONGCANG_URL = "https://raw.githubusercontent.com/google/fonts/main/ofl/longcang/LongCang-Regular.ttf"
LONGCANG_PATH = FONT_CACHE_DIR / "LongCang-Regular.ttf"
EXCALIFONT_LATIN = VENDOR_DIR / "Excalifont-Latin.woff2"
EXCALIFONT_GREEK = VENDOR_DIR / "Excalifont-Greek.woff2"
ROUGH_JS = VENDOR_DIR / "rough.js"

BROWSER_CANDIDATES = [
    # macOS
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
    # Linux
    "google-chrome",
    "google-chrome-stable",
    "chromium",
    "chromium-browser",
    "microsoft-edge",
    # Windows
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'nonce-__NONCE__'; style-src 'nonce-__NONCE__'; img-src data:; font-src data:; base-uri 'none'; form-action 'none'" />
<style nonce="__NONCE__">
  __FONT_FACES__
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: __W__px;
    height: __H__px;
    overflow: hidden;
  }
  svg {
    width: __W__px;
    height: __H__px;
    display: block;
  }
  text {
    white-space: pre;
  }
  text.ff-hand {
    font-family: __HAND_FONT_FAMILY__;
  }
  text.ff-sans {
    font-family: 'Helvetica Neue', 'PingFang SC', sans-serif;
  }
  text.ff-mono {
    font-family: ui-monospace, 'SFMono-Regular', Menlo, monospace;
  }
</style>
<script nonce="__NONCE__">__ROUGH_JS__</script>
</head>
<body>
<svg id="s" xmlns="http://www.w3.org/2000/svg" preserveAspectRatio="xMidYMid meet"></svg>
<script id="slide-data" type="application/json" nonce="__NONCE__">__RENDER_DATA__</script>
<script nonce="__NONCE__">
const { scene, frameId, viewBox } = JSON.parse(document.getElementById("slide-data").textContent);

const SVG_NS = "http://www.w3.org/2000/svg";
const svg = document.getElementById("s");
svg.setAttribute("viewBox", viewBox);
const rc = typeof window.rough !== "undefined" ? window.rough.svg(svg) : null;
const bg = scene.appState?.viewBackgroundColor ?? "#f7f7ea";
const background = CSS.supports("color", bg) ? bg : "#f7f7ea";
document.body.style.backgroundColor = background;
svg.style.backgroundColor = background;

function el(tag, attrs = {}) {
  const n = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v !== null && v !== undefined) n.setAttribute(k, String(v));
  }
  return n;
}

function catmullRomPath(pts) {
  if (pts.length < 2) return "";
  if (pts.length === 2) return `M ${pts[0][0].toFixed(2)} ${pts[0][1].toFixed(2)} L ${pts[1][0].toFixed(2)} ${pts[1][1].toFixed(2)}`;
  let d = `M ${pts[0][0].toFixed(2)} ${pts[0][1].toFixed(2)}`;
  for (let i = 0; i < pts.length - 1; i++) {
    const p0 = pts[Math.max(0, i - 1)];
    const p1 = pts[i];
    const p2 = pts[i + 1];
    const p3 = pts[Math.min(pts.length - 1, i + 2)];
    const cp1x = p1[0] + (p2[0] - p0[0]) / 6;
    const cp1y = p1[1] + (p2[1] - p0[1]) / 6;
    const cp2x = p2[0] - (p3[0] - p1[0]) / 6;
    const cp2y = p2[1] - (p3[1] - p1[1]) / 6;
    d += ` C ${cp1x.toFixed(2)} ${cp1y.toFixed(2)}, ${cp2x.toFixed(2)} ${cp2y.toFixed(2)}, ${p2[0].toFixed(2)} ${p2[1].toFixed(2)}`;
  }
  return d;
}

function drawArrowhead(g, pPrev, pTip, stroke, sw, rough, seed) {
  const ang = Math.atan2(pTip[1] - pPrev[1], pTip[0] - pPrev[0]);
  const len = Math.max(11, Math.min(18, 9 + sw * 2.2));
  const spread = 0.45;
  const a1 = [pTip[0] - len * Math.cos(ang - spread), pTip[1] - len * Math.sin(ang - spread)];
  const a2 = [pTip[0] - len * Math.cos(ang + spread), pTip[1] - len * Math.sin(ang + spread)];
  if (rc && rough > 0) {
    g.appendChild(rc.linearPath([a1, pTip, a2], {
      stroke, strokeWidth: sw, roughness: rough * 0.75, bowing: 0.6, seed: seed + 17,
    }));
  } else {
    g.appendChild(el("path", {
      d: `M ${a1[0].toFixed(2)} ${a1[1].toFixed(2)} L ${pTip[0].toFixed(2)} ${pTip[1].toFixed(2)} L ${a2[0].toFixed(2)} ${a2[1].toFixed(2)}`,
      fill: "none", stroke, "stroke-width": sw, "stroke-linecap": "round", "stroke-linejoin": "round",
    }));
  }
}

function roundedRectPath(x, y, w, h, r) {
  const rad = Math.min(r, w / 2, h / 2);
  return (
    `M ${(x + rad).toFixed(2)} ${y.toFixed(2)} ` +
    `L ${(x + w - rad).toFixed(2)} ${y.toFixed(2)} ` +
    `Q ${(x + w).toFixed(2)} ${y.toFixed(2)}, ${(x + w).toFixed(2)} ${(y + rad).toFixed(2)} ` +
    `L ${(x + w).toFixed(2)} ${(y + h - rad).toFixed(2)} ` +
    `Q ${(x + w).toFixed(2)} ${(y + h).toFixed(2)}, ${(x + w - rad).toFixed(2)} ${(y + h).toFixed(2)} ` +
    `L ${(x + rad).toFixed(2)} ${(y + h).toFixed(2)} ` +
    `Q ${x.toFixed(2)} ${(y + h).toFixed(2)}, ${x.toFixed(2)} ${(y + h - rad).toFixed(2)} ` +
    `L ${x.toFixed(2)} ${(y + rad).toFixed(2)} ` +
    `Q ${x.toFixed(2)} ${y.toFixed(2)}, ${(x + rad).toFixed(2)} ${y.toFixed(2)} Z`
  );
}

const files = scene.files || {};

for (const e of scene.elements || []) {
  if (e.isDeleted || e.type === "frame" || e.type === "magicframe") continue;
  if (frameId && e.frameId !== frameId) continue;

  const g = el("g", { opacity: (e.opacity ?? 100) / 100 });
  if (e.angle) {
    const cx = e.x + (e.width || 0) / 2;
    const cy = e.y + (e.height || 0) / 2;
    g.setAttribute("transform", `rotate(${((e.angle * 180) / Math.PI).toFixed(2)} ${cx.toFixed(2)} ${cy.toFixed(2)})`);
  }

  const stroke = e.strokeColor === "transparent" ? "none" : (e.strokeColor || "#1e2428");
  const fill = !e.backgroundColor || e.backgroundColor === "transparent" ? "none" : e.backgroundColor;
  const sw = e.strokeWidth ?? 2;
  const rough = e.roughness ?? 1;
  const seed = e.seed || 42;
  const dash = e.strokeStyle === "dashed" ? [8, 6] : e.strokeStyle === "dotted" ? [2.5, 5] : undefined;

  const roughOpts = {
    stroke,
    strokeWidth: sw,
    roughness: rough * 0.95,
    bowing: 0.9,
    seed,
    fill: fill === "none" ? undefined : fill,
    fillStyle: e.fillStyle === "hachure" ? "hachure" : e.fillStyle === "cross-hatch" ? "cross-hatch" : "solid",
    hachureGap: Math.max(4, sw * 4),
    fillWeight: sw * 0.5,
    strokeLineDash: dash,
    disableMultiStroke: rough === 0,
  };

  if (e.type === "rectangle") {
    const r = e.roundness ? Math.min(18, Math.min(e.width, e.height) * 0.22) : 0;
    if (rc && rough > 0) {
      if (r > 0) {
        g.appendChild(rc.path(roundedRectPath(e.x, e.y, e.width, e.height, r), roughOpts));
      } else {
        g.appendChild(rc.rectangle(e.x, e.y, e.width, e.height, roughOpts));
      }
    } else {
      g.appendChild(el("rect", {
        x: e.x, y: e.y, width: e.width, height: e.height, rx: r, ry: r,
        fill, stroke, "stroke-width": sw,
        "stroke-dasharray": dash ? dash.join(" ") : null,
      }));
    }
  } else if (e.type === "diamond") {
    const pts = [
      [e.x + e.width / 2, e.y],
      [e.x + e.width, e.y + e.height / 2],
      [e.x + e.width / 2, e.y + e.height],
      [e.x, e.y + e.height / 2],
    ];
    if (rc && rough > 0) {
      g.appendChild(rc.polygon(pts, roughOpts));
    } else {
      const d = "M " + pts.map((p) => `${p[0].toFixed(2)} ${p[1].toFixed(2)}`).join(" L ") + " Z";
      g.appendChild(el("path", { d, fill, stroke, "stroke-width": sw, "stroke-linejoin": "round" }));
    }
  } else if (e.type === "ellipse") {
    const cx = e.x + e.width / 2, cy = e.y + e.height / 2;
    if (rc && rough > 0) {
      g.appendChild(rc.ellipse(cx, cy, e.width, e.height, roughOpts));
    } else {
      g.appendChild(el("ellipse", {
        cx, cy, rx: e.width / 2, ry: e.height / 2,
        fill, stroke, "stroke-width": sw,
        "stroke-dasharray": dash ? dash.join(" ") : null,
      }));
    }
  } else if (e.type === "line" || e.type === "arrow" || e.type === "freedraw") {
    const pts = (e.points || []).map((p) => [e.x + p[0], e.y + p[1]]);
    if (pts.length >= 2) {
      const isClosed = pts.length >= 4 && Math.hypot(pts[0][0] - pts[pts.length - 1][0], pts[0][1] - pts[pts.length - 1][1]) < 1.5;
      if (isClosed) {
        if (rc && rough > 0) {
          g.appendChild(rc.polygon(pts.slice(0, -1), roughOpts));
        } else {
          const d = "M " + pts.map((p) => `${p[0].toFixed(2)} ${p[1].toFixed(2)}`).join(" L ") + " Z";
          g.appendChild(el("path", { d, fill, stroke, "stroke-width": sw, "stroke-linejoin": "round" }));
        }
      } else if (pts.length >= 3 && (e.roundness || e.type === "freedraw")) {
        if (rc && rough > 0) {
          g.appendChild(rc.curve(pts, { ...roughOpts, fill: undefined }));
        } else {
          g.appendChild(el("path", {
            d: catmullRomPath(pts), fill: "none", stroke, "stroke-width": sw,
            "stroke-linecap": "round", "stroke-dasharray": dash ? dash.join(" ") : null,
          }));
        }
      } else {
        if (rc && rough > 0) {
          g.appendChild(rc.linearPath(pts, { ...roughOpts, fill: undefined }));
        } else {
          const d = "M " + pts.map((p) => `${p[0].toFixed(2)} ${p[1].toFixed(2)}`).join(" L ");
          g.appendChild(el("path", {
            d, fill: "none", stroke, "stroke-width": sw,
            "stroke-linecap": "round", "stroke-linejoin": "round",
            "stroke-dasharray": dash ? dash.join(" ") : null,
          }));
        }
      }
      if (e.type === "arrow" && e.endArrowhead === "arrow") {
        drawArrowhead(g, pts[pts.length - 2], pts[pts.length - 1], stroke, sw, rough, seed);
      }
      if (e.type === "arrow" && e.startArrowhead === "arrow") {
        drawArrowhead(g, pts[1], pts[0], stroke, sw, rough, seed + 5);
      }
    }
  } else if (e.type === "image") {
    const f = files[e.fileId];
    if (typeof f?.dataURL === "string" && /^data:image\\/[a-z0-9.+-]+(?:;[^,]*)?,/i.test(f.dataURL)) {
      g.appendChild(el("image", {
        href: f.dataURL, x: e.x, y: e.y, width: e.width, height: e.height,
        preserveAspectRatio: "xMidYMid meet",
      }));
    }
  } else if (e.type === "text") {
    const fs = e.fontSize || 20;
    const lh = e.lineHeight || 1.25;
    const lines = (e.text || "").split("\\n");
    const align = e.textAlign || "left";
    const anchor = align === "center" ? "middle" : align === "right" ? "end" : "start";
    const tx = align === "center" ? e.x + e.width / 2 : align === "right" ? e.x + e.width : e.x;
    const ffClass = e.fontFamily === 2 ? "ff-sans" : e.fontFamily === 3 ? "ff-mono" : "ff-hand";
    const t = el("text", { x: tx, y: e.y, fill: stroke, "font-size": fs, "text-anchor": anchor, class: ffClass });
    lines.forEach((ln, idx) => {
      const sp = el("tspan", { x: tx, y: e.y + fs * 0.88 + idx * fs * lh });
      sp.textContent = ln;
      t.appendChild(sp);
    });
    g.appendChild(t);
  }
  svg.appendChild(g);
}
</script>
</body>
</html>
"""


def ensure_cached_font(url, dest_path: Path, label: str):
    """Ensure an open-source CJK handwriting font is cached locally (atomic write)."""
    if dest_path.exists() and dest_path.stat().st_size > 500_000:
        return dest_path
    FONT_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    tmp_path = dest_path.with_suffix(dest_path.suffix + ".tmp")
    try:
        print(f"Downloading open-source {label} font (one-time cache)...", file=sys.stderr)
        with urllib.request.urlopen(url, timeout=15) as resp:
            tmp_path.write_bytes(resp.read())
        tmp_path.replace(dest_path)
        return dest_path
    except Exception as exc:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        print(f"WARNING: Could not download {label} font ({exc}); CJK text will use system fallback.", file=sys.stderr)
        return None


def ensure_xiaolai_font():
    """Ensure official Xiaolai CJK handwriting font is cached locally."""
    return ensure_cached_font(XIAOLAI_URL, XIAOLAI_PATH, "Xiaolai")


def _font_format_for(path: Path):
    ext = path.suffix.lower()
    return {
        ".otf": "opentype",
        ".woff2": "woff2",
        ".woff": "woff",
    }.get(ext, "truetype")


def _font_data_url(path: Path):
    # Inline the font so Chromium can render with its local-file restrictions enabled.
    extension = path.suffix.lower().lstrip(".")
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:font/{extension};base64,{encoded}"


def build_font_faces_css(font_spec="default"):
    """Return (font_faces_css, hand_font_family_css) for default or custom CJK handwriting."""
    rules = []
    if EXCALIFONT_LATIN.exists():
        rules.append(
            f"@font-face {{ font-family: 'Excalifont'; src: url('{_font_data_url(EXCALIFONT_LATIN)}') format('woff2'); "
            f"unicode-range: U+20-7E, U+A0-FF, U+2013-2026, U+2122, U+2212; font-display: block; }}"
        )
    if EXCALIFONT_GREEK.exists():
        rules.append(
            f"@font-face {{ font-family: 'Excalifont'; src: url('{_font_data_url(EXCALIFONT_GREEK)}') format('woff2'); "
            f"unicode-range: U+370-3FF; font-display: block; }}"
        )

    spec = (font_spec or "default").strip()
    if spec.lower() in ("default", "xiaolai"):
        xl = ensure_xiaolai_font()
        if xl and xl.exists():
            rules.append(
                f"@font-face {{ font-family: 'Xiaolai'; src: url('{_font_data_url(xl)}') format('truetype'); font-display: block; }}"
            )
        return "\n  ".join(rules), "'Excalifont', 'Xiaolai', 'PingFang SC', cursive, sans-serif"

    if spec.lower() == "longcang":
        custom_path = ensure_cached_font(LONGCANG_URL, LONGCANG_PATH, "Long Cang (Google Fonts)")
    else:
        custom_path = Path(spec).expanduser().resolve()
        if not custom_path.exists():
            raise FileNotFoundError(f"Custom font file not found: {custom_path}")

    if custom_path and custom_path.exists():
        fmt = _font_format_for(custom_path)
        rules.insert(
            0,
            f"@font-face {{ font-family: 'CustomHand'; src: url('{_font_data_url(custom_path)}') format('{fmt}'); font-display: block; }}",
        )
        # Put CustomHand first so Chinese + Latin share one cohesive pen, while Greek/math symbols fall back to Excalifont.
        return "\n  ".join(rules), "'CustomHand', 'Excalifont', 'PingFang SC', cursive, sans-serif"

    return "\n  ".join(rules), "'Excalifont', 'PingFang SC', cursive, sans-serif"


def find_browser(explicit=None):
    if explicit:
        p = Path(explicit)
        if p.exists():
            return str(p)
        found = shutil.which(explicit)
        if found:
            return found
        raise FileNotFoundError(f"Browser not found: {explicit}")
    for cand in BROWSER_CANDIDATES:
        if Path(cand).exists():
            return cand
        found = shutil.which(cand)
        if found:
            return found
    raise RuntimeError(
        "No Chrome/Chromium/Edge binary found for rendering. Pass --browser /path/to/chrome."
    )


def slugify(text):
    clean = re.sub(r'[\\/:*?"<>|]+', "-", (text or "").strip())
    clean = re.sub(r"\s+", "-", clean).strip("-")
    return clean[:48] or "slide"


def collect_slides(scene):
    els = [e for e in scene.get("elements", []) if not e.get("isDeleted")]
    frames = [e for e in els if e.get("type") in ("frame", "magicframe")]
    if frames:
        frame_ids = {f["id"] for f in frames}
        content = [e for e in els if e.get("type") not in ("frame", "magicframe")]
        if content and not any(e.get("frameId") in frame_ids for e in content):
            raise ValueError(
                "The canvas contains Frames, but no drawing elements belong to them. "
                "Attach the content to its Frames before exporting, or remove the Frames to export the free canvas."
            )
        frames.sort(key=lambda f: (round(f["y"] / 300), f["x"]))
        return [
            {
                "fid": f["id"],
                "name": f.get("name") or f"slide-{idx + 1:02d}",
                "x": f["x"],
                "y": f["y"],
                "w": int(round(f["width"])),
                "h": int(round(f["height"])),
            }
            for idx, f in enumerate(frames)
        ]

    if not els:
        return [{"fid": None, "name": "canvas", "x": 0, "y": 0, "w": 1280, "h": 720}]
    xs, ys = [], []
    for e in els:
        if e.get("points"):
            for px, py in e["points"]:
                xs.append(e["x"] + px)
                ys.append(e["y"] + py)
        else:
            xs.extend([e["x"], e["x"] + e.get("width", 0)])
            ys.extend([e["y"], e["y"] + e.get("height", 0)])
    pad = 64
    min_x, max_x = min(xs) - pad, max(xs) + pad
    min_y, max_y = min(ys) - pad, max(ys) + pad
    return [{
        "fid": None,
        "name": "canvas",
        "x": min_x,
        "y": min_y,
        "w": max(320, int(round(max_x - min_x))),
        "h": max(180, int(round(max_y - min_y))),
    }]


def render_slides_to_pngs(scene, slides, browser, png_dir, scale=2, font_spec="default"):
    font_css, hand_family = build_font_faces_css(font_spec)
    rough_js = ROUGH_JS.read_text(encoding="utf-8") if ROUGH_JS.exists() else ""
    nonce = secrets.token_urlsafe(24)
    png_dir.mkdir(parents=True, exist_ok=True)
    rendered = []

    with tempfile.TemporaryDirectory() as tmp:
        tp = Path(tmp)
        prof = str(tp / "chrome-profile")
        html_file = tp / "slide.html"
        for idx, sl in enumerate(slides, 1):
            vb = f"{sl['x']} {sl['y']} {sl['w']} {sl['h']}"
            # HTML still recognizes closing tags inside a non-executable script block.
            render_data = json.dumps({"scene": scene, "frameId": sl["fid"], "viewBox": vb}, ensure_ascii=False)
            render_data = render_data.replace("<", "\\u003c")
            html = (
                HTML_TEMPLATE
                .replace("__NONCE__", nonce)
                .replace("__HAND_FONT_FAMILY__", hand_family)
                .replace("__W__", str(sl["w"]))
                .replace("__H__", str(sl["h"]))
                .replace("__ROUGH_JS__", rough_js)
                .replace("__FONT_FACES__", font_css)
                .replace("__RENDER_DATA__", render_data)
            )
            html_file.write_text(html, encoding="utf-8")
            png_name = f"{idx:02d}-{slugify(sl['name'])}.png"
            out_png = png_dir / png_name
            cmd = [
                browser,
                "--headless=new",
                f"--user-data-dir={prof}",
                "--disable-background-networking",
                "--disable-gpu",
                "--hide-scrollbars",
                "--virtual-time-budget=2500",
                f"--window-size={sl['w']},{sl['h']}",
                f"--force-device-scale-factor={scale}",
                f"--screenshot={out_png}",
                html_file.as_uri(),
            ]
            res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
            if res.returncode != 0 or not out_png.exists():
                raise RuntimeError(f"Chrome render failed on slide {idx}: {res.stderr[:400]}")
            rendered.append((sl, out_png))
    return rendered


def export_pptx(rendered, out_pptx: Path):
    from pptx import Presentation
    from pptx.util import Inches

    first_sl = rendered[0][0]
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = round(prs.slide_width * first_sl["h"] / first_sl["w"])
    blank = prs.slide_layouts[6]

    for page, png_path in rendered:
        width = prs.slide_width
        height = round(width * page["h"] / page["w"])
        if height > prs.slide_height:
            height = prs.slide_height
            width = round(height * page["w"] / page["h"])
        left = (prs.slide_width - width) // 2
        top = (prs.slide_height - height) // 2
        slide = prs.slides.add_slide(blank)
        slide.shapes.add_picture(str(png_path), left, top, width=width, height=height)

    prs.save(str(out_pptx))


def export_pdf(rendered, out_pdf: Path):
    from PIL import Image

    imgs = [Image.open(p).convert("RGB") for _, p in rendered]
    try:
        imgs[0].save(str(out_pdf), "PDF", resolution=144.0, save_all=True, append_images=imgs[1:])
    finally:
        for im in imgs:
            im.close()


def load_scene(path: Path):
    """Load an Excalidraw scene from .excalidraw JSON or uncompressed Obsidian .excalidraw.md."""
    raw = path.read_text(encoding="utf-8")
    if path.name.endswith(".excalidraw.md"):
        m = re.search(r"```json\s*\n(.*?)\n```", raw, flags=re.DOTALL)
        if m:
            return json.loads(m.group(1))
        if "```compressed-json" in raw:
            raise ValueError(
                f"{path.name} uses Obsidian compressed-json. In Obsidian, run command "
                "'Excalidraw: Decompress current Excalidraw file' (or export .excalidraw) before exporting."
            )
        raise ValueError(f"Could not locate ```json drawing block in {path.name}")
    return json.loads(raw)


def main():
    parser = argparse.ArgumentParser(description="Export Excalidraw frames to multi-page PPTX, PDF, and Retina PNGs.")
    parser.add_argument("input", type=Path, help="Input .excalidraw or uncompressed .excalidraw.md file")
    parser.add_argument("--formats", nargs="+", choices=["pptx", "pdf", "png"], default=["pptx", "pdf", "png"],
                        help="Output formats (default: pptx pdf png)")
    parser.add_argument("--out-dir", type=Path, default=None, help="Output directory (default: next to input file)")
    parser.add_argument("--scale", type=int, default=2, help="Device scale factor for PNG rendering (default: 2)")
    parser.add_argument("--browser", type=str, default=None, help="Path to Chrome/Chromium/Edge binary")
    parser.add_argument("--font", type=str, default="default",
                        help="Handwriting font for export: 'default' (Excalifont + Xiaolai), 'longcang' (open-source Long Cang XingShu), or path to a local .ttf/.otf/.woff2 file")
    parser.add_argument("--single-png", type=Path, default=None,
                        help="Render only the first frame/canvas to a specific PNG path and exit")
    args = parser.parse_args()

    if not args.input.exists():
        parser.error(f"Input file not found: {args.input}")

    if not args.single_png:
        for format_name, module, package in (
            ("pptx", "pptx", "python-pptx"),
            ("pdf", "PIL.Image", "Pillow"),
        ):
            if format_name not in args.formats:
                continue
            try:
                importlib.import_module(module)
            except ImportError:
                parser.error(f"{format_name.upper()} export requires {package}. "
                             f"Run: python3 -m pip install {package}")

    try:
        scene = load_scene(args.input)
        slides = collect_slides(scene)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    browser = find_browser(args.browser)

    if args.single_png:
        with tempfile.TemporaryDirectory() as tmp:
            rendered = render_slides_to_pngs(scene, slides[:1], browser, Path(tmp), scale=args.scale, font_spec=args.font)
            args.single_png.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(rendered[0][1], args.single_png)
        print(f"PNG:  {args.single_png} ({args.single_png.stat().st_size // 1024} KB)")
        return 0

    out_dir = args.out_dir or args.input.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = args.input.stem

    keep_png = "png" in args.formats
    tmp_ctx = None if keep_png else tempfile.TemporaryDirectory()
    png_dir = (out_dir / f"{stem}_slides") if keep_png else Path(tmp_ctx.name)

    try:
        rendered = render_slides_to_pngs(scene, slides, browser, png_dir, scale=args.scale, font_spec=args.font)
        print(f"Rendered {len(rendered)} slide(s) from {args.input.name}")
        if keep_png:
            for _, p in rendered:
                print(f"  PNG:  {p} ({p.stat().st_size // 1024} KB)")
        if "pptx" in args.formats:
            out_pptx = out_dir / f"{stem}.pptx"
            export_pptx(rendered, out_pptx)
            print(f"  PPTX: {out_pptx} ({out_pptx.stat().st_size // 1024} KB)")
        if "pdf" in args.formats:
            out_pdf = out_dir / f"{stem}.pdf"
            export_pdf(rendered, out_pdf)
            print(f"  PDF:  {out_pdf} ({out_pdf.stat().st_size // 1024} KB)")
    finally:
        if tmp_ctx:
            tmp_ctx.cleanup()
    return 0


if __name__ == "__main__":
    sys.exit(main())
