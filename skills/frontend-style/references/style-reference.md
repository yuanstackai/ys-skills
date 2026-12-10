# 前端样式工程细则

按当前项目的框架、设计系统和规模选择适用章节；不要为小项目创建不必要的层级。

## 核心原则

- 样式优先由 Design Token 驱动。颜色、间距、字体、圆角、阴影、层级、动画时长等高频值应沉淀为 token，避免在组件里散落临时值。
- 样式命名表达职责，不表达偶然视觉。优先 `errorText`、`cardHeader`、`primaryAction`，避免 `redText`、`bigBox`、`margin20`。
- 全局样式只放基础规则、token、theme、utility 和通用组件样式；业务组件样式靠近组件或 feature。
- 样式不应绑定具体业务模型。`OrderStatusTag` 这类业务组件放 feature 内，基础样式只提供可复用的状态、布局和视觉能力。
- 可访问性是样式基线：focus-visible、hover、active、disabled、loading、error、对比度和 reduced motion 都要被考虑。
- 字阶与间距要表达任务层级：同级内容使用一致的字体角色、基线、对齐和间距；主操作与次要操作不能只靠颜色区分。检查真实长文案、空值和窄屏后的换行与截断。
- 不追求一次性完整设计系统。小项目可以轻量 token + 局部样式，中大型项目再引入主题、CSS Layer、utility 和组件样式分层。

## 推荐目录

小型项目可以保持轻量：

```txt
src/
  styles/
    tokens.css
    globals.css
    index.css
```

中大型项目可采用分层结构：

```txt
src/
  styles/
    base/
    tokens/
    themes/
    utilities/
    animations/
    components/
    layouts/
    index.css
```

职责边界：

- `base/`：reset、normalize、全局字体、基础排版和 HTML 默认样式。
- `tokens/`：颜色、间距、字体、圆角、阴影、z-index、动画时长、断点等设计 token。
- `themes/`：light、dark、brand 或其他主题，通过覆盖语义 token 实现。
- `utilities/`：少量通用工具类，如 flex、grid、display、spacing、text。已有 Tailwind/UnoCSS 时不要重复造完整 utility 系统。
- `animations/`：可复用 keyframes 和动画 token。
- `components/`：通用组件样式，如 button、modal、table、card；业务组件样式不放这里。
- `layouts/`：容器、栅格、页面骨架、导航区域等布局样式。
- `index.css`：统一样式入口，避免组件随意 import 全局样式。

按需创建目录，不为了完整性创建空目录。

## Token、Theme、Component 链路

样式系统应尽量遵循：

```txt
Design Token
  -> Theme
    -> Component Style
      -> Page Composition
```

基础 token 描述原始设计尺度：

```css
:root {
  --color-blue-600: #2563eb;
  --spacing-2: 8px;
  --font-size-sm: 12px;
  --radius-md: 8px;
}
```

语义 token 描述使用意图：

```css
:root {
  --color-primary: var(--color-blue-600);
  --color-surface: #ffffff;
  --color-text: #111827;
}
```

主题通过覆盖语义 token 实现：

```css
[data-theme='dark'] {
  --color-surface: #0f172a;
  --color-text: #f8fafc;
}
```

组件只消费语义 token：

```css
.button {
  background: var(--color-primary);
  border-radius: var(--radius-md);
}
```

避免组件直接写主题颜色、一次性 hex 值或与主题无关的硬编码。

## CSS Layer 与优先级

支持现代 CSS 时，优先使用 `@layer` 管理级联顺序：

```css
@layer reset, tokens, base, utilities, components, overrides;
```

推荐优先级从低到高：

```txt
reset -> tokens -> base -> utilities -> components -> modules -> overrides
```

原则：

- 低层定义基础能力，高层只做更具体的组件或页面表达。
- 避免深选择器和大量 `!important`；如果需要频繁覆盖，通常是层级或组件边界出了问题。
- `overrides` 只用于第三方组件库修正或短期兼容，并写清作用范围。

## 组件样式策略

根据组件归属选择样式位置：

- 基础 UI 组件：可使用 `styles/components/` 或组件旁的 CSS Modules，取决于项目约定。
- 通用组件：优先使用组件局部样式，必要的公共视觉能力沉淀为 token 或通用 class。
- 业务组件：样式靠近 `features/{feature}/components/`，不要放入全局 `styles/components/`。
- 页面样式：优先组合布局、组件和 utility；页面私有样式放页面附近或路由模块内。

组件局部样式适合使用 CSS Modules、Scoped CSS、SCSS Module、Styled Components 或 Emotion。无论使用哪种方案，都应保持：

- 私有样式不污染全局。
- className 或 styled component 名称表达结构和职责。
- 复杂状态样式有明确状态名，例如 `isActive`、`isDisabled`、`hasError`。
- Props 不直接传递任意颜色和间距，除非组件设计目标就是可配置视觉。

## Utility CSS 与 Tailwind/UnoCSS

如果项目使用 Tailwind、UnoCSS、WindiCSS 等 utility 方案：

- utility 框架不应替代 Design Token；配置应尽量映射到 token。
- `tailwind.config` / `uno.config` 中的颜色、间距、字体、圆角应来自 CSS 变量或 token 源。
- 业务组件可以使用 utility class，但复杂重复组合应抽为组件、样式模块或可复用 class。
- 不要在同一组件里混用大量 utility class、行内样式和全局覆盖，除非项目已有明确约定。

示例：

```js
theme: {
  colors: {
    primary: 'var(--color-primary)',
    surface: 'var(--color-surface)'
  }
}
```

## 响应式与布局

- 默认采用 Mobile First，断点使用项目已有 token 或配置。
- 常见断点可作为默认参考：`sm 640px`、`md 768px`、`lg 1024px`、`xl 1280px`、`2xl 1536px`。
- 容器宽度、栅格、侧边栏、工具栏等布局能力优先沉淀到 layout 或 utility 层。
- 固定格式 UI 要使用稳定尺寸约束，例如 `minmax()`、`clamp()`、`aspect-ratio`、`min-width`、`max-width`，避免内容变化导致布局跳动。
- 不使用 viewport width 直接缩放正文或控件字号；字体尺度应来自 token 或清晰的响应式规则。
- 对关键任务至少检查实际可用的窄屏与宽屏视口：阅读顺序、主操作可见性、表单标签与错误位置、焦点路径和完成反馈。记录已检查的尺寸与未覆盖条件，不把 CSS 断点存在当成适配验收。

## 动画与动效

- 动画时长、缓动、延迟使用 token，例如 `--duration-fast`、`--duration-normal`、`--ease-out`。
- 可复用 keyframes 放 `styles/animations/`，局部一次性动效靠近组件。
- 状态变化优先使用简单过渡，避免无意义的大面积动画。
- 尊重 `prefers-reduced-motion`：

```css
@media (prefers-reduced-motion: reduce) {
  * {
    animation-duration: 0.01ms;
    transition-duration: 0.01ms;
  }
}
```

## 可访问性样式

样式审查必须检查：

- 文本和关键 UI 对比度足够。
- 键盘焦点状态清晰，优先使用 `:focus-visible`。
- hover、active、disabled、selected、error、loading 状态不只依赖颜色。
- 可点击区域足够大，移动端触控目标稳定。
- 暗色模式下边框、阴影和 disabled 状态仍可辨认。

示例：

```css
.button:focus-visible {
  outline: 2px solid var(--color-focus-ring);
  outline-offset: 2px;
}
```

## 性能与体积

- 避免深层选择器、昂贵滤镜、大量全局选择器和高频动画。
- 中大型项目关注 CSS bundle，按页面或功能懒加载重样式，例如 editor、dashboard、report。
- 清理未使用样式，但不要依赖手工删除；优先使用框架、构建工具或 utility 框架的 purge/content 配置。
- 第三方组件库覆盖要集中管理，避免散落在页面和组件里。

## Design System 同步

有设计系统或 Figma 来源时，推荐建立：

```txt
Figma Tokens
  -> Code Tokens
    -> Theme
      -> Components
```

可使用 Style Dictionary、Token Studio、Theo 或项目已有脚本同步 token。不要手工在多个文件里维护同一颜色、间距或字体定义。

## 审查重点

审查样式工程时优先看：

- 是否存在大量硬编码颜色、间距、z-index、阴影和动画时间。
- 全局样式是否过大，是否污染组件局部样式。
- 主题是否通过 token 覆盖，而不是靠页面或组件条件样式硬切。
- `components`、`features`、`pages` 的样式是否边界清楚。
- Tailwind/utility、CSS Modules、全局 CSS 是否混用失控。
- 是否有深选择器、`!important`、重复 class 和临时覆盖。
- 响应式、暗色模式、焦点状态、disabled/error/loading 是否完整。
