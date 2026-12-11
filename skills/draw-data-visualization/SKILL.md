---
name: draw-data-visualization
description: Use when authoring OpenChart VizSpec or custom D3 data visualizations from authorized structured data, including charts, tables, networks, flows, maps, interactive stories and framework integration; not for data collection, PPT native objects, or standalone logo/icon design.
metadata:
  source: https://github.com/tryopendata/skills/tree/main/plugins/openchart/skills/openchart
---

# Data Visualization with OpenChart

Standalone SVG logos/icons are outside this data-visualization task. Choose an available SVG/design capability for those requests; this skill does not require installing another plugin.

## Task boundary and acceptance

Input: user-provided or authorized data, field meanings, units, source/date, intended comparison and delivery target. Output: VizSpec JSON (or explicit D3 source when needed), field/unit mapping, source attribution, package/tool version and actual validation/rendering status. Do not invent observations or treat reference examples as sourced current data. This skill does not collect data, publish a site or upload private datasets.

Keep this centrally maintained OpenChart authoring capability independently usable. A surrounding workflow may consume its chart/data artifacts; do not use another SOP's node guidance, prompts or state as its implementation.

Before executing SQL or sending inline rows to an MCP, confirm the selected tool/account and data scope are authorized. Query reuse does not inherit permission from an unrelated task. Missing MCP/package/browser support means deliver a clearly labeled unrendered JSON draft, with the exact missing dependency; do not claim engine validation or visual acceptance and do not install/download dependencies automatically.

Acceptance requires correct fields, units, aggregation, stacking and honest scales; successful `validateSpec` alone is insufficient. When rendering is available, inspect desktop and compact layouts for labels, annotations, legends and accessibility using [visual QA](references/visual-qa.md). Use an available browser/screenshot tool, without requiring a particular CLI skill. If no render was performed, record that limitation.

Upstream links below identify the API authority; this local directory has no bundled runtime. The Skill resources are MIT licensed ([LICENSE](LICENSE)); this is distinct from the renderer's package license. This local copy is not maintained by an installed upstream plugin manager. Source evidence and local maintenance are recorded in [来源与维护](来源与维护.md).

## Static charts

When the requested deliverable is a standalone PNG, JPEG or SVG and no particular chart engine is required, use an already available local plotting tool, such as Matplotlib or Pillow for simple static charts. Preserve a runnable chart source and the data or source reference. Check aggregation, units, labels, font coverage and the real rendered artifact. The OpenChart requirements below apply to VizSpec, not to a chart produced directly by a plotting tool.

## Source of truth: load the types first

**Before authoring or modifying a spec, load the OpenChart type definitions.** They are the canonical source for field shapes, enums, and defaults. This skill complements the types — it does not replace them. When this skill and the types disagree, the types win.

Try these locations in order; stop at the first one that resolves:

1. **Installed package** (most common): `node_modules/@opendata-ai/openchart-core/dist/index.d.ts`. The full chart, table, graph, sankey, tilemap, and map spec surface is rolled into this single bundled `.d.ts`.
2. **Source repo** (if you're working in the openchart monorepo): `packages/core/src/types/spec.ts` and `packages/core/src/types/layout.ts`. JSDoc comments here are richer than the bundled `.d.ts`.
3. **Published CDN** (no local install, authorized network available): `https://unpkg.com/@opendata-ai/openchart-core@<version>/dist/index.d.ts`, pinned to the intended runtime version. Do not mix latest types with an older installed renderer.
4. **GitHub raw** (if unpkg is unreachable, or you want the richer source JSDoc): `https://raw.githubusercontent.com/tryopendata/openchart/main/packages/core/src/types/spec.ts`. For version-exact types, pin to a release tag instead of `main`: `https://raw.githubusercontent.com/tryopendata/openchart/core-v<version>/packages/core/src/types/spec.ts`, matching `<version>` to the installed `@opendata-ai/*` package version. Note `main` may document unpublished surface.
5. **Fallback:** if none of the above are reachable, use the type sketches only for a draft and **flag the uncertainty**. Canonical types, engine validation and rendering remain unverified.

The names worth grepping for once you have a types file open: `ChartSpec`, `TableSpec`, `GraphSpec`, `SankeySpec`, `TileMapSpec`, `GeoMapSpec` (+ `GeoMapGeo`, `GeoMapPointsLayer`), `MarkType` (the 16-mark union), `Encoding`, `EncodingChannel`, `MarkDef`, `Chrome`, `Metric`, `EndpointLabelsConfig`, `Annotation` (union), `TextAnnotation`, `RangeAnnotation`, `RefLineAnnotation`, `LegendConfig`, `LabelSpec`, `SeriesStyle`, `AnimationSpec`, `ThemeConfig`, `A11yConfig`, `SeriesSearchConfig`, `YouDrawItConfig`.

## Rendering via MCP

When using the authorized OpenData `openchart` MCP, structured outputs, or engine validation, read [MCP rendering and schema interfaces](references/rendering.md#rendering-via-mcp). Use version-matched types and validate before rendering; missing tools retain the unrendered-draft boundary above. Framework setup remains in the same [rendering reference](references/rendering.md).

## What this skill carries that the types don't

The types tell you the shape of a valid spec. This skill carries the things types can't express:

- **Behavioral defaults that live in the normalizer/compiler**, not in the type signature. (E.g. bar and area both default to stacked when colored; grouped/overlap behavior requires explicit `stack: null`.)
- **Cross-field interactions and truth tables.** (E.g. how `legend.show`, `endpointLabels`, and the legacy end-of-line labels interact.)
- **Runtime semantics.** (E.g. legend toggle recompiles, rebalances the y-axis, locks the color scale, hides per-series UI, refuses to hide the last visible series.)
- **Editorial judgment.** (E.g. when to pick a bar vs a line, color strategy, annotation density, data-resolution budgets.)
- **Worked examples** for common stories.
- **Failure modes and gotchas** that you'd only learn after rendering and looking at the result.

If you find yourself restating a field shape this skill already documents, prefer the types — they're authoritative and won't drift.

**Core concept:** Write a VizSpec JSON object, render with `<Chart>` / `<DataTable>` / `<Graph>` / `<Sankey>` / `<TileMap>` / `<GeoMap>` (React/Vue/Svelte) or `createChart()` / `createTable()` / `createGraph()` / `createSankey()` / `createTileMap()` / `createGeoMap()` (vanilla JS). The engine validates, compiles, and renders. Specs are plain JSON, no imperative drawing. See https://github.com/tryopendata/openchart for the rendering engine.

**CSS is required.** Import the installed framework package's `styles.css` explicitly at the app entry point (see the rendering reference); a component import alone is insufficient. CDN/standalone HTML needs an explicit `<link>` pinned to the same package version as the renderer:

```html
<link rel="stylesheet" href="https://esm.sh/@opendata-ai/openchart-vanilla@<version>/styles.css">
```

See [rendering reference](references/rendering.md) for details.

## Chart Selection Decision Tree

```
Single KPI / KPI row         -> spec.metrics: Metric[] (label+value+delta, rendered between subtitle and chart)
Temporal x-axis column?      -> 1 series: line | 2-5 series: line + color | 6+: filter to top 5
Categorical + numeric?       -> Ranked list: bar (horizontal) | Periodic (Q1, Jan): bar (vertical) | 2-6 composition: arc
Two numeric columns?         -> point (optional size/color for 3rd/4th dims)
Categorical + series + num?  -> stacked bar (use color for series)
Distribution/spread?         -> circle (strip plot) | many observations per group: beeswarm
Change between two values?   -> range (dumbbell / arrow / floating bar per category)
Part-to-whole as counts?     -> waffle ("x of 100" unit grid)
Election / legislature seats?-> parliament (hemicycle) | half-donut result: arc + startAngle/endAngle
Daily value over a year?     -> calendar (GitHub-style heatmap)
Nodes + edges / network?     -> graph (force/radial/hierarchical layout)
Flow between stages?         -> sankey (source/target/value)
US state-level data?         -> tilemap (state codes + values, equal-weight grid)
Real geography / shapes?     -> map (TopoJSON choropleth; counties, countries, or points over a basemap)
Tabular data overview?       -> table (with sparklines, heatmaps, bars)
Scroll-driven narrative?     -> chart story (base spec + patch steps, see references/story.md)
Default                      -> bar
```

## Visualization Types

Use the decision tree above, then the relevant [mark/type reference](references/标记与交互行为.md#visualization-types). It preserves data models, bar orientation, arc variants, specialized mark behavior, and replacements for collapsed aliases. For mark-object configuration and examples, read [Mark](references/标记与交互行为.md#mark-charts-only). Read only the sections needed for the selected visualization.

## Reference Routing

**Always load when generating a new chart spec:** [encoding-channels.md](references/encoding-channels.md), [format-strings.md](references/format-strings.md), [color-strategy.md](references/color-strategy.md)

| When the task involves... | Load |
| --- | --- |
| Multiple layers, overlays, or independent y-scales | [图层与双轴.md](references/图层与双轴.md) |
| Legends, multi-series endpoint labels, legend clicks, label density | [图例与标签行为.md](references/图例与标签行为.md) |
| Mark-specific behavior, interaction, accessibility options, chrome or KPI metrics | Relevant section of [标记与交互行为.md](references/标记与交互行为.md) |
| Data resolution, spec delivery checks or rendering gotchas | [数据分辨率与交付检查.md](references/数据分辨率与交付检查.md) |
| Adding annotations, callouts, reference lines | [annotations.md](references/annotations.md) |
| onEdit callback, selection, inline editing | [editing.md](references/editing.md) |
| Responsive layout, mobile, breakpoint overrides | [responsive.md](references/responsive.md) |
| Theme customization (colors, fonts, spacing) | [theme.md](references/theme.md) |
| Data transforms (window, filter, aggregate, etc.) | [data-transforms.md](references/data-transforms.md) |
| Rendering setup (React, Vue, Svelte, vanilla) | [rendering.md](references/rendering.md) |
| Choosing chart type for a story | [chart-selection.md](references/chart-selection.md) |
| Writing titles, subtitles, annotation text | [editorial-writing.md](references/editorial-writing.md) |
| Font sizing, type hierarchy | [typography.md](references/typography.md) |
| Per-series visual overrides (dashed lines, opacity) | [series-styles.md](references/series-styles.md) |
| Gradient fills (linear, radial, per-mark) | [gradients.md](references/gradients.md) |
| Entrance animations, easing, stagger, reduced motion | [animation.md](references/animation.md) |
| Sankey diagram (flows between stages) | [sankey.md](references/sankey.md) |
| US state tile grid map | [tilemap.md](references/tilemap.md) |
| Geo map: choropleth, symbol/point layer, projections, TopoJSON joins | [map.md](references/map.md) |
| Scroll-driven chart story (scrollytelling) | [story.md](references/story.md) |
| Final design quality check | [design-review.md](references/design-review.md) |
| Checking rendered output for defects | [visual-qa.md](references/visual-qa.md) |

**Common reference bundles:**
- **New chart:** encoding-channels + format-strings + color-strategy + editorial-writing + (mark-specific ref)
- **Design polish:** design-review + visual-qa + editorial-writing
- **D3 infographic:** d3-core-patterns + infographic-design + (topic-specific D3 ref)

## Spec discriminant

- **Charts** use `mark` (16 marks: `"bar"`, `"line"`, `"area"`, `"point"`, `"circle"`, `"arc"`, `"text"`, `"rule"`, `"tick"`, `"rect"`, `"lollipop"`, `"beeswarm"`, `"range"`, `"waffle"`, `"calendar"`, `"parliament"`).
- **Tables, graphs, sankey, tilemap, geo maps** use `type` (`"table"` | `"graph"` | `"sankey"` | `"tilemap"` | `"map"`).

For the full top-level shape — every optional field, exact enum values, defaults — load `ChartSpec`, `TableSpec`, `GraphSpec`, `SankeySpec`, `TileMapSpec`, `GeoMapSpec` from `index.d.ts` (see "Source of truth" above).

For cross-field defaults, accessibility options, chrome and KPI behavior, read [top-level behavior](references/标记与交互行为.md#top-level-behavior-chrome-and-metrics) when those features are used.

## Encoding Channels (Charts Only)

Charts map data to visuals via encoding channels: `x`, `y`, `color`, `size`, `detail`, `key`, `x2`, `y2`, `opacity`, `strokeDash`, `angle`, `text`, `tooltip`, `theta`, `facet`. Each channel is an `EncodingChannel` (`field`, `type`, `aggregate`, `axis`, `scale`, `bin`, `timeUnit`, `sort`, `format`, `title`, `stack`, `condition`, `value`). For the full shape and enum values: load `Encoding` and `EncodingChannel` from `index.d.ts`.

**Behavior the types don't tell you:**

- `field` + `type` is the minimum for any channel. `type` must be one of `"quantitative" | "temporal" | "nominal" | "ordinal"` — picking the wrong one is the most common spec authoring bug (see [Spec Anti-Patterns](references/数据分辨率与交付检查.md#spec-anti-patterns)).
- `axis.format` is **d3-format with a literal-suffix extension** (e.g. `".1f%"`). The literal suffix is OpenChart's add-on; native d3 doesn't support it. See [format-strings.md](references/format-strings.md) for the full table and percent-form pitfall.
- `scale.nice: true` is the default for quantitative and temporal scales — it rounds the domain outward to clean tick values. On temporal scales this can shift the domain by years; set `nice: false` when you need precise control.
- `stack` defaults to stacked (`"zero"`) when colored for both bar and area; line = n/a. Set `stack: null` for grouped/overlap behavior. See the per-mark default table in [encoding-channels.md](references/encoding-channels.md).
- See [encoding-channels.md](references/encoding-channels.md) for conditional encoding examples and the full per-channel guide.

## Data Transforms (Charts Only)

Apply transforms (filter, bin, calculate, timeUnit, aggregate, fold, window) to data before encoding. Transforms run in array order. Filters support data-relative time references for temporal fields. See [data transforms reference](references/data-transforms.md).

## Format Strings

Use the existing [format strings reference](references/format-strings.md) for axis, label and table formats. **Critical:** when `12.5` already means 12.5%, use `".1f%"`; `".1%"` multiplies it by 100 and produces 1,250.0%. Keep axis and data-label units consistent.

## Per-Series Styling (Charts Only)

Use `seriesStyles: Record<string, SeriesStyle>` to override visuals for individual series, keyed by the color-field value. Use this for "highlight one series, dim the rest" patterns or for a dashed reference series alongside primary data. Field shape: `SeriesStyle` in `index.d.ts`. Editorial guidance + examples: [series-styles.md](references/series-styles.md).

## Before delivery

Before outputting a chart spec, run the [First Draft Checklist and Spec Anti-Patterns](references/数据分辨率与交付检查.md#first-draft-checklist). Check resolution before building large arrays; choose honest domains (bar/column lengths require a zero baseline), intentional stacking, units, color, annotations and label layout. Use [Known Gotchas](references/数据分辨率与交付检查.md#known-gotchas) for the relevant rendering behavior. Report source/version, actual validation, rendered layouts and any unavailable checks under the task acceptance contract above.

## Custom D3.js Infographics

When a visualization goes beyond what declarative specs can handle (creative metaphors, unusual layouts, treemaps, generative art), fall back to raw D3.js + SVG. Note: sankey, tilemap, and geo maps (choropleth + symbol) are first-class types with their own spec formats (see [references/sankey.md](references/sankey.md), [references/tilemap.md](references/tilemap.md), and [references/map.md](references/map.md)), and **scrollytelling is now first-class too** -- use the chart story API (base spec + patch steps) instead of hand-rolling D3 scroll effects (see [references/story.md](references/story.md)). Use the D3 reference only for heavily customized layouts. These references cover D3 implementation patterns:

| Topic | Reference |
| --- | --- |
| D3 selections, scales, axes, margin convention | [references/d3/d3-core-patterns.md](references/d3/d3-core-patterns.md) |
| Tufte principles, storytelling, publication design | [references/d3/infographic-design.md](references/d3/infographic-design.md) |
| Path morphing, generative art, creative coding | [references/d3/advanced-techniques.md](references/d3/advanced-techniques.md) |
| D3 transitions, scroll effects, easing, timing | [references/d3/animation-transitions.md](references/d3/animation-transitions.md) |
| Treemap, sunburst, sankey diagrams | [references/d3/chart-hierarchy.md](references/d3/chart-hierarchy.md) |
| D3 color APIs, programmatic palette generation, contrast checking | [references/d3/color-palettes.md](references/d3/color-palettes.md) |
| SVG text wrapping, collision detection, leader lines, ARIA | [references/d3/typography-labels.md](references/d3/typography-labels.md) |
| viewBox, ResizeObserver, responsive SVG patterns | [references/d3/responsive-svg.md](references/d3/responsive-svg.md) |
