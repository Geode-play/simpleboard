<p align="center">
  <img src="./assets/icon.png" alt="Simpleboard" width="88" />
</p>

<h1 align="center">Simpleboard</h1>

<p align="center">
  <b>Subtract clutter. Leave room for thinking.</b><br />
  <a href="./README.md">中文</a> &nbsp;|&nbsp; English
</p>

An Agent Skill that turns ideas, notes, and derivations into clean, **100% editable** hand-drawn Excalidraw whiteboards. It organizes reasoning and color logic first, renders native single-page or multi-slide vector canvases where every word, equation, and arrow can be freely edited, **supports live presenting & sketching in Obsidian or Excalidraw Web**, and **exports standard `.pptx`, `.pdf`, and 2× Retina PNGs**.

---

## Two Visual Styles

Both handwritten styles draw on public mathematics lectures by Fields Medalists.

- **Dark Chalkboard** — Based on the handwritten slides of 2022 Fields Medalist **Maryna Viazovska** for her prize lecture at ICM 2022 in Helsinki. [On Discrete Fourier Uniqueness Sets in Euclidean Space](https://www.youtube.com/watch?v=Uh2gqiEC6eM&t=26142s)
- **Light Ink Notes** — Based on the handwritten slides of 2026 Fields Medalist **Hong Wang** for her invited lecture at ICM 2026 in Philadelphia. [Restricted Orthogonal Projections](https://www.youtube.com/watch?v=jAkrFOp2BtE)

<table>
  <tr>
    <td width="50%">
      <img src="./examples/images/showcase-dark-carousel.gif" alt="Reconstructed chalkboard slides from Maryna Viazovska’s lecture" />
      <p align="center"><sub><b>Dark Chalkboard · Maryna Viazovska Lecture Reconstruction</b></sub></p>
    </td>
    <td width="50%">
      <img src="./examples/images/showcase-light-carousel.gif" alt="Reconstructed handwritten slides from Hong Wang’s lecture" />
      <p align="center"><sub><b>Light Ink Notes · Hong Wang Lecture Reconstruction</b></sub></p>
    </td>
  </tr>
</table>

---

## Thought Has a Shape

Great explanations don't belong inside rigid card templates. When an argument carries its own flow, color, and breathing room, **thought naturally reveals its shape**. Simpleboard distills that "reasoning first, drawing second" workflow into four restrained rules:

1. **Color-Logic Map** — Lock each accent color to a concrete concept before drawing: track the same object across formulas, diagrams, and conclusions without opposing concepts colliding.
2. **Lecture Archetypes (`A1`–`A5`)** — Switch naturally across five lecture patterns by explanatory job instead of stamping `Title + Diagram + Summary Box` onto every slide.
3. **Purposeful Visuals & Whitespace** — Draw a diagram only when space, proportion, or trajectory clarifies faster than prose; strip decorative cards and leave full editability to the speaker.
4. **Automated Quality Gate** — Validate bounds, WCAG ≥ 4.5:1 highlight contrast, arrow-over-text collisions, and raw ASCII math, then inspect 2× PNG renders before delivery.

---

## When to Use Simpleboard

| Great Fit | Not Designed For |
|---|---|
| Math & physics derivations, worked problems (native sub/superscripts, stacked fractions, `∫`/`∮`, `ℏ`) | Marketing decks, promotional posters |
| Language notes, science mechanisms, mental models & study sheets | Decorative quote cards, social thumbnails |
| Systems/architecture talks & live whiteboards you want to **edit and sketch on** | Dense financial tables, BI dashboards |

> **Language note**: Native `Excalifont` looks lightest and sharpest in **all-English prose and math/physics notation**. Chinese boards include dedicated handwriting font options and CJK spacing tuning.

---

## How to Use

### 1. Install the Skill (Pick One)

**Option A · Command line:**

```bash
# Via skills CLI (Claude Code / Codex / Antigravity / etc.)
npx skills add https://github.com/Geode-play/simpleboard --skill simpleboard

# Or clone directly into your skills folder
git clone https://github.com/Geode-play/simpleboard ~/.claude/skills/simpleboard   # Claude Code
git clone https://github.com/Geode-play/simpleboard ~/.agents/skills/simpleboard   # Codex / Antigravity / Agent Skills
```

**Option B · Ask your Agent to install it for you:**

> "Install simpleboard by cloning `https://github.com/Geode-play/simpleboard` into my skills directory."

### 2. Four Everyday Ways to Prompt It

Chat naturally — optionally specify **`dark` / `light`**, **single page / N slides**, **English / Chinese**, and **`.excalidraw` or Obsidian `.excalidraw.md`** (otherwise the Agent picks the best fit):

| What You Have | Copy-Paste Prompt | What You Get |
|---|---|---|
| **A topic** | `Use simpleboard (dark chalkboard) to draw a single English board explaining Quantum Tunneling.` | Unframed free canvas with clear visual hierarchy |
| **Raw notes / article** | `Use simpleboard (light ink) to turn these notes into a 3-slide 16:9 deck (.excalidraw.md): [paste notes]` | Progressive multi-slide deck (no repeated PPT title bars) |
| **A math/physics problem** | `Use simpleboard (light ink) for 2 slides: Slide 1 Cauchy-Schwarz intuition, Slide 2 a worked problem.` | Stacked fractions, color-matched steps & equality check |
| **An existing board** | `Refine Slide 2 on this canvas to break down the derivation further while keeping my edits.` | In-place revision preserving your own annotations |

> **Quick accuracy reminder**: The skill automatically checks layout, contrast, and text collisions, but **the underlying subject matter is still AI-generated** — give formulas, facts, and derivations a quick human check before teaching or publishing. Because every canvas is **100% editable**, fixing anything takes seconds directly on the board.

### 3. Open, Edit, Present & Export

- **Obsidian (Recommended for live talks)**: Install the **Excalidraw** plugin (plus **Slideshow** from its Script Engine store for fullscreen presenting and **live sketching**). Save as `.excalidraw.md` to open directly; you can also mount a custom local handwriting font in plugin settings.
- **Excalidraw Web (Zero install)**: Drag any `.excalidraw` file straight into [excalidraw.com](https://excalidraw.com) to edit immediately.
- **Export to `.pptx` / `.pdf` / 2× PNG**: **Simply ask your Agent** — e.g., *"Export this deck to PPTX and PDF"* or *"Export this Chinese board as a Retina PNG using the Long Cang handwriting font"* (any local `.ttf` / `.otf` font also works; requires Chrome or Edge locally).
  The first export may download fonts. Each PPTX slide is an image, and you can edit the text, formulas, and shapes in the original Excalidraw canvas.

---

## Examples

### 1. All-English One-Pagers (4 Distinct Domains · Dark & Light)

<table>
  <tr>
    <td width="50%">
      <img src="./examples/images/10-quantum-tunneling-dark.png" alt="Quantum Tunneling — Dark Chalkboard" />
      <p align="center"><sub><b>Physics · Quantum Tunneling</b> (Dark) · Schrödinger equation, evanescent decay &amp; transmission</sub></p>
    </td>
    <td width="50%">
      <img src="./examples/images/11-crispr-cas9-light.png" alt="How CRISPR-Cas9 Edits DNA — Light Ink" />
      <p align="center"><sub><b>Molecular Biology · How CRISPR-Cas9 Edits DNA</b> (Light) · Double helix, Cas9 envelope &amp; repair fork</sub></p>
    </td>
  </tr>
  <tr>
    <td width="50%">
      <img src="./examples/images/12-prisoners-dilemma-light.png" alt="The Prisoner's Dilemma — Light Ink" />
      <p align="center"><sub><b>Economics / Game Theory · The Prisoner's Dilemma</b> (Light) · Dual-color 2×2 matrix &amp; dominance arrows</sub></p>
    </td>
    <td width="50%">
      <img src="./examples/images/08-neural-network-dark.png" alt="How Neural Networks Learn — Dark Chalkboard" />
      <p align="center"><sub><b>AI · How Neural Networks Learn</b> (Dark) · Forward pass, loss, backpropagation &amp; gradient update</sub></p>
    </td>
  </tr>
</table>

### 2. Multi-Slide Continuous Deck (3-Slide English)

Only Slide 1 introduces the topic; Slides 2 and 3 open directly with blue follow-up questions, carrying the exact same color grammar forward (`Snapshots → Branch & Merge → Merge vs. Rebase`):

<table>
  <tr>
    <td width="33.3%">
      <img src="./examples/images/deck-git-p1.png" alt="How Git Actually Works — Slide 1" />
      <p align="center"><sub><b>1/3</b> · Immutable snapshots &amp; pointers</sub></p>
    </td>
    <td width="33.3%">
      <img src="./examples/images/deck-git-p2.png" alt="How Git Actually Works — Slide 2" />
      <p align="center"><sub><b>2/3</b> · Branching &amp; two-parent merge</sub></p>
    </td>
    <td width="33.3%">
      <img src="./examples/images/deck-git-p3.png" alt="How Git Actually Works — Slide 3" />
      <p align="center"><sub><b>3/3</b> · Merge vs. Rebase</sub></p>
    </td>
  </tr>
</table>

### 3. Recommended Use Cases: Lecture Notes & Study Sheets

<table>
  <tr>
    <td width="50%">
      <img src="./examples/images/deck-cs-p1.png" alt="Cauchy-Schwarz Slide 1" />
      <p align="center"><sub><b>Math Notes · Cauchy–Schwarz 1/2</b> · Vector projection intuition</sub></p>
    </td>
    <td width="50%">
      <img src="./examples/images/deck-cs-p2.png" alt="Cauchy-Schwarz Slide 2" />
      <p align="center"><sub><b>Math Notes · Cauchy–Schwarz 2/2</b> · Stacked fractions &amp; equality check</sub></p>
    </td>
  </tr>
  <tr>
    <td width="50%">
      <img src="./examples/images/01-english-prepositions-light.png" alt="English Prepositions in/on/at" />
      <p align="center"><sub><b>English Notes · in / on / at</b> · 3D → 2D → 0D spatial intuition</sub></p>
    </td>
    <td width="50%">
      <img src="./examples/images/02-english-articles-light.png" alt="English Articles" />
      <p align="center"><sub><b>English Notes · Articles as Camera Focus</b></sub></p>
    </td>
  </tr>
</table>

### 4. Chinese Typography Tuning & Custom Handwriting Fonts

Tailored for denser CJK characters with suitable handwriting fonts, lighter type scales, generous line height (`1.42`), and compact inline highlights. To switch handwriting fonts, **simply ask your Agent** (for example, to export with the open-source **Long Cang** XingShu font or any handwriting font installed on your computer). Below are samples using the default font and Long Cang:

<table>
  <tr>
    <td width="50%">
      <img src="./examples/images/06-three-act-story-light.png" alt="Three-Act Story Curve" />
      <p align="center"><sub><b>Writing Note · Three-Act Story Curve</b> (Light · Default Xiaolai font)</sub></p>
    </td>
    <td width="50%">
      <img src="./examples/images/13-euler-formula-cn-dark-longcang.png" alt="Euler's Identity — Long Cang XingShu Sample" />
      <p align="center"><sub><b>Chinese Dark · Euler's Identity</b> (Exported in open-source Long Cang XingShu)</sub></p>
    </td>
  </tr>
</table>

> All examples above are 100% original creations. Their editable `.excalidraw` source files and sample exports live in [`examples/`](./examples/) — drop any file into Excalidraw or Obsidian to try them yourself.

---

## License

Code and documentation are released under the [MIT License](./LICENSE). Bundled third-party assets in `scripts/vendor/` (Excalifont, Rough.js, and on-demand cached open-source fonts) retain their respective licenses; see [LICENSES.txt](./scripts/vendor/LICENSES.txt).
