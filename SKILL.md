---
name: simpleboard
description: Generate clean, editable Excalidraw hand-drawn whiteboards and multi-page slide decks inspired by mathematicians' lecture notes, plus export frames to standard multi-page PPTX, PDF, and Retina PNGs. Trigger when the user asks to turn a topic, note, concept, or text into a hand-drawn whiteboard, Excalidraw diagram, lecture board, chalkboard/ink-note slide, or editable visual explainer ("做成手写白板", "生成 Excalidraw", "黑板板书", "浅色手写讲义", "导出 PPTX/PDF 幻灯片").
---

# Simpleboard

Turn any topic, concept, or raw note into a **clean, calm, fully editable Excalidraw whiteboard** — built on **clear teaching logic first, visual translation second**.

> **Core philosophy:** *Explain clearly first; give information subtraction; leave space for thinking.* Every stroke, color, frame, and diagram must serve comprehension. Zero decorative clutter.

## Workflow

Determine the explanatory task and information relationships before choosing a visual layout. The following steps are a workflow, not a prescribed page template.

### 1. Organize Information First: Archetype Storyboard (Phase A)
Read [references/principles.md](references/principles.md) and [references/archetypes.md](references/archetypes.md) before designing any page. Before choosing coordinates or graphics, draft an internal **Archetype Storyboard** for each page:

1. **Establish the content and check it before layout.** Identify the intended audience and each page's explanatory job. With supplied text of any length, preserve its claims, scope and key qualifications while turning the relationships it expresses into diagrams, labels or visual comparisons when they help. Follow any request to keep the wording verbatim and flag material issues separately. When starting from a topic, filling gaps in notes or adding substantive context to a script, take responsibility for the claims you add. Verify material facts, formulas and data using reliable sources or a derivation as appropriate. Check strong claims against a counterexample and limit each conclusion to the conditions that support it. See [the review examples](references/principles.md#check-content-before-layout).
2. **Pick a lecture archetype (`A1`–`A5`) by job:** Choose from the 5 mathematician-derived archetypes in [references/archetypes.md](references/archetypes.md) (`A1` prose+inline sketch, `A2` formula-led breakdown, `A3` question→transformation/derivation, `A4` visual+marginal derivation, `A5` open spatial contrast). Avoid repeating the same archetype on adjacent pages unless progressively layering the same diagram.
3. **Ground symbols, premises & color-logic map:** Define unfamiliar terms and symbols where they become necessary, accounting for audience and earlier pages. Distinguish an example from a general claim. Before drawing, write a brief **Color-Logic Map** for this specific work (not a fixed universal palette, but a clear, intuitive mapping tailored to the topic's logic — just like mathematicians do in the references):
   - **Traceability:** Keep the same concept, variable, or component in the same color across definitions, diagrams, and derived results (e.g., formula highlight matches diagram outline and final transformed term).
   - **No collision of opposites:** Never assign the same accent color to two contrasting or opposing concepts (e.g., an anchor point vs. an event disconnected from it).
   - **No semantic pollution:** Once a color is bound to a specific concept in this work, do not casually reuse it for unrelated section headers, lead-in sentences, or decorative borders; keep neutral narration and structure in primary ink (`white`/`muted` on dark, `ink`/`blue` on light).
4. **Decide title & diagram necessity:**
   - **Single concept / one-pager** → Default to an unframed, free canvas (`use_free_canvas()`) unless presentation/fixed-size export is requested. Title may be **centered or left-aligned** based on composition.
   - **Multi-page deck** → Use Frames sized for presentation or export (`1280×720` is an optional 16:9 starting point). Typically **only Page 1 carries a topic title** (centered or left-aligned); subsequent pages open directly with a formula (`A2`), follow-up question (`A3`), or visual+margin notes (`A4`).
   - **Diagrams are optional:** Use a diagram only when space, proportion, direction, overlap, or trajectory makes the step clearer than clean equations or text.
5. **Comprehension check:** From the intended audience's perspective, trace what the page claims, what makes it true, and how to read any figure that supports it. Keep the words or visual labels the reader needs to make those connections.

### 2. Translate Script to Board (The 4 Visual Principles)
Once the Board Script reads clearly on its own, apply the **4 Visual Principles** from [references/principles.md](references/principles.md) to translate it onto the canvas:
1. **Visual Relation（关系可视化，按需使用）**: Use a visual model when it clarifies a relationship; connect objects and their annotations with consistent visual cues.
2. **Partition（内容分区）**: Group related information through proximity, visual hierarchy and consistent color roles; do not impose a fixed number of sections.
3. **Hierarchy & Emphasis（层级与强调）**: Make the hierarchy clear through scale, spacing, ink and selective marks. Highlighters, thin frames and underlines can also distinguish meaningful objects or relationships, as the light-style references show; decide their number and placement from the explanation rather than applying a fixed quota.
4. **Density, rhythm & whitespace（疏密节奏与留白）**: Match density to the material and reference. A continuous, denser derivation can be as appropriate as a sparse diagram. Keep necessary wording and qualifications; use whitespace to serve focus. Choose straight or curved lines and alignments because they explain a relationship, not to manufacture a handwritten look.

**Hard Anti-Patterns (Never Do These):**
- Do not force content into decorative card grids, repetitive arrow chains, a fixed diagram/text split, or a per-page PPT template (`Title → Subtitle → Diagram → Bottom Summary Box` stamped onto every slide). In continuous multi-page notes, Page 1 introduces the topic; later pages do **not** need a slide title or summary banner — open them directly with a formula, follow-up question, derivation, or diagram continuing the previous page.
- Do not add labels, marks or decoration without an information function, or remove necessary context to make a page look sparse. Choose emphasis based on this page's explanation. **Do not automatically draw a horizontal underline beneath a page's main title** — neither reference style underlines top titles by default (only underline a specific inline phrase or mid-page lead-in when it clarifies hierarchy).
- Do not write raw ASCII math like `f_E`, `ε_0`, `|P_θ(E)|_δ`, `δ^{1/2}`, `∑_{j=0}^{k}`, or raw combining vector arrows (`U+20D7`) in plain `text()`. Use `BoardBuilder.math_text()`, `highlighted_math()`, `math_frac()`, `math_sum()`, and `math_int()` — `math_text()` supports recursive nested scripts (`e^{-x^2}`, `e^{-E_i / (k_B T)}`), inline stacked fractions (`\frac{num}{den}`), font-independent drawn physics accents (`\vec{E}` / `E⃗`, `\hat{r}` / `r̂`, `\dot{q}` / `q̇`, `\ddot{x}` / `ẍ`, `\bar{ψ}` / `ψ̄`), and inline box symbols (`[[tallbox:blue]]`, `[[sqbox:red]]`). `validate_excalidraw.py` warns on raw ASCII math and unrendered `U+20D7` automatically.
- Do not place low-contrast colored text on colored highlights (for example, red ink on a pink/magenta highlighter). Keep highlighted text in high-contrast dark ink (`#25271f`, WCAG contrast `≥ 4.5:1`); `light_ink.py` and `validate_excalidraw.py` enforce this check.

### 3. Select Visual Style
Pick the style matching user preference (or choose the best fit and state it):
- **Dark Chalkboard（深色粉笔板书）**: Read [references/style-chalk-dark.md](references/style-chalk-dark.md). Best for math/AI/mechanism curves, deep focus, high contrast.
- **Light Ink Notes（浅色手写讲义）**: Read [references/style-ink-light.md](references/style-ink-light.md). Best for language notes, structured comparisons, step-by-step lessons, printable/iPad study cards.

Keep the two styles' palettes and information organization distinct. Within each style, apply established styles consistently to the same information roles across works and pages; follow user-confirmed mappings. Where no cross-work mapping is established, choose one based on the reference and content, make it consistent within the work, and do not invent a universal color meaning. For light-style work use the user's accepted Kakeya v6 palette as the current baseline, with the reference-derived additions and caveats in the light-style guide.

Before drawing, inspect the bundled reference contact sheet for the chosen style — [references/ref-sheet-light.png](references/ref-sheet-light.png) or [references/ref-sheet-dark.png](references/ref-sheet-dark.png) — and compare the resulting page against them at page and detail scale: information density and grouping, role/color correspondence, typography, marks, and the relation of text to visual objects. Respect the user's requested language; English and Chinese handwriting may render differently.

### 4. Generate Valid, Editable `.excalidraw` JSON (Use Shared Primitives)
- **Preferred builder:** Use `BoardBuilder(style='light'|'dark')` in `scripts/board_primitives.py` (backed by `scripts/light_ink.py` and `scripts/dark_chalk.py`) to generate valid, editable Excalidraw JSON with consistent palette roles, WCAG contrast enforcement, z-order layering, centered or left-aligned text, curved arrows, axes, and focus boxes — rather than hand-crafting raw JSON dictionaries from scratch.
- Use `inline_line(id, x, y, spans)` for mixed ink or emphasis on one line. Pass strings and dictionaries with `text`, optional `role`, and optional `highlight_role`. Include spaces at phrase boundaries. Highlights use a marker on light paper and colored chalk with an underline on dark boards.
- Center a formula with `math_text(id, 0, y, expression, centered_at=cx)` (supports inline `\frac{num}{den}`, `\vec{E}`, and nested scripts). For integrals (`∫`, `∮`, `∬`, `∭`), use `math_int(id, x, y, lower, sup_text=upper, symbol='∫')` and place the integrand after the returned `end_lx` with a small gap. To frame existing content, pass its elements (for example, `formula['elements']`) to `box_around(id, elements, pad=12, role=...)`.
- Save to the path requested by the user, then the applicable project or user default; only if none exists use the current working directory with a descriptive filename (`<topic>.excalidraw` for universal web/desktop use, or `<topic>.excalidraw.md` when delivering directly into an Obsidian vault with the Excalidraw plugin — `BoardBuilder.save()`, `validate_excalidraw.py`, and `export_deck.py` all natively support both `.excalidraw` and uncompressed `.excalidraw.md`). For revisions of the same content, edit the current canvas while preserving user edits; create another only when requested. When a live editor and a supported native editing route exist, inspect its current state and prefer that route over overwriting the file.
- Use `fontFamily: 5` (Excalifont; relies on app CJK handwriting fallback such as XiaoLai / Hannotate SC).
- Every element MUST have a unique `id`, valid `x/y/width/height`, finite `points` (for `line`/`arrow`), and exact `frameId` matching its parent Frame (or `null` for free canvas).
- Keep fills and outlines cleanly editable; when combining a translucent color wash with a crisp outline, use separate elements (`dark_chalk.wash_box` / `BoardBuilder.focus_box`) so users can drag and edit effortlessly.

### 5. Mandatory Closed-Loop Validation & Visual Inspection (Phase B Gate)
Do **not** deliver immediately after generating JSON. Complete this automated quality gate first:
1. **Run hard geometry, contrast, collision & rhythm validation:**
   ```bash
   python3 scripts/validate_excalidraw.py <output.excalidraw>
   ```
   For fixed-size Frames, add `--frame-size 宽 高`. Fix **all** reported `ERROR`s (geometry, bounds, low text-on-fill contrast `< 4.5`) and inspect `WARN`s (text-to-text overlap, arrow/line crossing text, highlight z-order occlusion, margin balance, and multi-frame PPT headline monotony).
2. **Mandatory PNG render & visual self-fix pass:**
   Render preview PNGs to a temporary/scratch directory outside the user's vault:
   ```bash
   python3 scripts/export_deck.py <output.excalidraw> --single-png /tmp/preview.png --scale 2
   python3 scripts/export_deck.py <output.excalidraw> --formats png --out-dir /tmp/simpleboard-preview
   ```
   Use `--single-png` for a free canvas or a single Frame. For a deck, use `--formats png` to inspect every Frame. `--single-png` renders only the first Frame. For Chinese boards, you can optionally pass `--font longcang` (open-source flowing XingShu) or `--font /path/to/local-font.ttf` to export with a unified custom handwriting font.
   Inspect **every rendered PNG** at both page scale and detail scale against the reference contact sheet (`ref-sheet-light.png` / `ref-sheet-dark.png`). Read the resulting page from the audience's viewpoint. Verify that edits for space preserved each key claim, its conditions and the clues that explain the figure. Then check reading order, color roles, label-to-arrow clearance, highlight fit, box padding and whitespace balance. Fix content or layout issues and re-render before final delivery.
   When the user also wants `.pptx` or `.pdf`, run `python3 scripts/export_deck.py <output.excalidraw>` without `--formats png`.
3. **Report verification limits:** If the intended editor or font cannot be inspected, report which renderer or font was verified.
