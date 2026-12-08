# Style Guide: Dark Chalkboard（深色粉笔板书）

Inspired by crisp dark lecture blackboards where white handwritten reasoning carries the main story and vivid chalk colors highlight structure, geometry, and key contrasts.

## Palette & Color Roles

| Role | Hex | Usage |
|---|---|---|
| **Board Background** | `#272727` | Rich matte slate blackboard (deep contrast for luminous chalk) |
| **Primary Chalk (Narration)** | `#f3f2ec` | Titles, main statements, core formulas |
| **Muted Chalk (Secondary)** | `#a3a6a0` | Citations (`Thm (...)`), axis ticks, quiet footnotes |
| **Accent Blue / Vivid Blue** | `#5ca8ff` / `#2382f6` | Geometric objects, cones/tori outlines (pair with deep wash `#0c4e9b` + `fillStyle: 'hachure'`) |
| **Accent Pink** | `#f78b94` | Hero curves, packed blobs, active planes, contrast objects |
| **Accent Yellow** | `#efe870` | Covering circles, key terms, critical conditions & highlights |
| **Accent Green** | `#92d852` | Spectra, inline keyword underlines + curved explanation arrows |
| **Accent Purple** | `#7d78f2` | Secondary curves (`best known density`, Fourier transforms) |

### Texture & Chalk Shading Rules (Lessons from Viazovska Originals)
- **Float freely on the slate — NO UI boxes, summary banners, or boxed node tags by default**: In Viazovska's originals, formulas, labels, and takeaways float directly on `#272727` slate with generous breathing room. Do **not** wrap formulas in glowing `focus_box` cards, draw full-width bottom summary banners, or box every flowchart label (which makes the board feel like dark-mode PowerPoint / Lucidchart instead of a blackboard). Reserve rectangles strictly for actual geometric containers (e.g. a `packing` square).
- **Keep 70–80% of text in crisp pure white (`white`), NOT `muted` gray**: Real chalk on a blackboard is bright white with selective vivid chalk accents (`blue`, `pink`, `yellow`, `green`). Do **not** wash out subtitles, body explanations, or step descriptions into `muted` gray (`#a3a6a0`); reserve `muted` strictly for tiny corner citations (`Thm (...)`), quiet dashed helper axes, and subtle tick labels.
- **Modest handwritten scale — no giant PPT title + gray subtitle stack**: Keep page titles calm (`26–29px`, matching `Potential energy` / `A menu of geometric problems` / `E_8 lattice`) and let white handwritten prose or a floating equation follow directly with generous dark slate around it.
- **Curved 3D organic surfaces (tori, spheres, saddles) — NEVER use uniform full-body `hachure` wallpaper**: fill the body with a **clean solid deep base** (e.g. `deep_blue` solid at 75–90% opacity), draw a crisp bright contour outline (`vivid_blue` / `blue`), and add **short directional contour ticks ONLY along curved rims & saddles** via `rim_hatch()`. Uniform full-shape `hachure` flattens curved manifolds into mechanical stripes; reserve `fill_style='hachure'` for flat/conical facets (e.g. a 3D linear-program cone) and small hand-shaded arrowheads.
- **3D wrapped curves (geodesics, equators, cross-sections)**: use `wrap_loop()` (solid front arc + dashed hidden back arc hugging the exact tube thickness) instead of a flat solid oval pasted on top.
- **Borderless solid chalk blobs** (`strokeColor: 'transparent'`) work better for packed objects (`packing`), while **ultra-delicate translucent fills (`opacity: 8–12%`)** with thin crisp outlines work better for overlapping sets (`covering`).
- **Inline keyword-to-definition arrows**: underline a single key term (`even`, `unimodular`, `kissing number`) in green/yellow and pull a gentle curved arrow directly to its formula or gloss — never put heavy rectangular cards around every point.

> Preserve established, user-confirmed role styles across works in this style. The table is a starting palette with example uses, not a confirmed universal mapping for each topic. Where a role has no established mapping, choose one for the content and keep it consistent within the work and across its pages.

## Typography & Stroke Rhythm
- **Font:** `fontFamily: 5` (Excalifont); inspect the actual target font and CJK fallback.
- **Chinese / CJK handwriting tuning:** Step Chinese sizes down ~2–3px vs. English (titles `25–27px`, body `18–19px`, annotations `15–16px`), set multi-line `line_height=1.42`, prefer short clauses over wide text bricks, and keep mathematical symbols/short Latin terms native to preserve airy chalkboard rhythm.
- Use size, weight and spacing to show the content's hierarchy. The references include continuous reasoning and formula-led pages as well as titled pages (with either centered or left-aligned titles depending on composition). Do not require a title, fixed left-only alignment, a uniform density or a preset number of annotations.
- Balance the entire composition and preserve useful breathing room; adjust density and margins to the explanation and reference. Color and hand-drawn strokes must clarify an object, relation, condition or emphasis.

## Signature Visual Techniques
1. **Color and geometry:** Use white for substantial narration and formulas; colored text, curves, outlines, fills and annotations distinguish meaningful roles. Transparent fills, solid areas and outlines are alternatives chosen for the object, not a single opacity recipe.
2. **Content-led flow:** Definition and local diagram, formula and relation, step-by-step derivation, dense theorem with notes, or chart and conclusion can each be appropriate. Follow the reading order instead of forcing a fixed split.
3. **Meaningful emphasis:** Underlines, arrows and local marks can connect a condition or conclusion to its object; use only when they help. Their number and appearance depend on the material.

When available, inspect the actual dark reference images and compare composition, density, color roles and text-to-diagram relationships against the rendered result. Otherwise use the bundled examples and report that direct reference comparison was unavailable.
