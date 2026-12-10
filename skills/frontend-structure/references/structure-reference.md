# 前端目录与依赖细则

结合框架约定和现有仓库增量采用，不为目录整齐而迁移无关文件。

## 规模判断

- 小型项目：页面少、业务域少、团队小，使用扁平结构即可，避免为未来假设创建空目录。
- 中型项目：有多个业务模块、共享组件、路由和 API 请求，推荐引入 `features/` 和清晰的共享层。
- 大型项目：业务域多、多人协作、跨页面状态复杂，需要明确依赖方向、模块出口和迁移边界。

用户没有说明规模时，根据现有页面、业务模块、依赖与协作事实判断，不先引入中型项目目录或预留层级。

## 推荐结构

小型项目可保持简洁：

```txt
src/
  components/
  hooks/
  pages/
  services/
  styles/
  utils/
  constants/
  types/
```

中大型项目可采用分层结构：

```txt
src/
  app/
  assets/
  components/
  config/
  constants/
  features/
  hooks/
  layouts/
  lib/
  pages/
  routes/
  services/
  stores/
  styles/
  types/
  utils/
```

常见职责：

- `app/`：应用入口、全局 Provider、初始化、全局错误边界。
- `assets/`：图片、字体、图标等静态资源。
- `components/`：不绑定具体业务域的共享组件，并按职责继续分层。
- `features/`：按业务领域组织的自包含模块。
- `pages/` 或框架路由目录：页面入口，负责组合布局和业务模块。
- `layouts/`：页面骨架和布局组件。
- `services/`：全局 API 客户端、跨业务外部服务调用。
- `stores/`：真正跨页面或跨业务的全局状态。
- `hooks/`、`utils/`、`constants/`、`types/`：仅放足够通用的能力。
- `lib/`：第三方库初始化和封装，例如 HTTP、日期、i18n、埋点。
- `config/`：环境变量读取、运行时配置、feature flag。
- `styles/`：全局样式、主题变量、设计 token。

按需保留目录，不为完整性创建空目录。

## 组件分层规范

前端组件要按职责分层，避免所有组件都堆进 `components/`。推荐结构：

```txt
src/
  components/
    ui/
    common/
    layout/
    data-display/
    data-entry/
    feedback/
  features/
    user/
      components/
    order/
      components/
  pages/
    UserPage.tsx
```

组件归类先问“是否绑定具体业务领域”。绑定领域模型、业务枚举、业务 Hook、业务 API 或业务 store 的组件，放 `features/{feature}/components/`；不绑定业务领域的共享组件才放 `components/`。

常见分层：

- `components/ui/`：基础 UI 组件，例如 `Button`、`Input`、`Select`、`Modal`、`Tooltip`、`Tabs`、`Badge`。不依赖业务数据、不请求接口、不访问全局 store、不写业务文案，行为通过 props 控制。
- `components/common/`：有轻量语义但不绑定领域的通用组件，例如 `EmptyState`、`LoadingState`、`ErrorState`、`ConfirmDialog`、`SearchBar`、`PageHeader`、`Pagination`。可跨页面复用，但不直接依赖某个 feature。
- `components/layout/` 或 `layouts/`：布局组件，例如 `AppLayout`、`DashboardLayout`、`AuthLayout`、`SidebarLayout`、`Header`、`Navigation`。只负责结构和区域组合，不处理具体业务数据。
- `components/data-display/`：数据展示组件，例如 `Table`、`Card`、`List`、`DescriptionList`、`Statistic`、`Timeline`、`Tag`。数据通过 props 传入，不在内部请求接口，复杂数据转换提前处理或抽到工具函数。
- `components/data-entry/`：数据录入组件，例如 `Form`、`FormItem`、`DatePicker`、`Upload`、`SearchInput`、`FilterPanel`。明确受控/非受控模式，校验和提交动作由外层或 Hook 承接。
- `components/feedback/`：反馈类组件，例如 `Alert`、`Toast`、`Notification`、`Skeleton`、`Progress`、`Result`、`Spin`。用于统一 loading、error、empty、progress 等状态反馈，文案可配置，不绑定具体业务流程。
- `features/{feature}/components/`：业务组件，例如 `OrderCard`、`OrderStatusTag`、`UserProfileForm`。可以依赖当前 feature 的 `types`、`constants`、`hooks`、`services`，默认只服务当前 feature。
- `pages/` 或框架约定页面目录：页面组件负责路由参数读取、页面级数据组织和模块组合，不沉淀可复用组件，也不堆复杂 UI 细节。
- `containers/` 或 feature 内 `containers/`：容器组件负责数据获取、状态连接、权限判断，把数据传给展示组件，不承担基础 UI 职责。

复合组件可以在所属分层下建目录：

```txt
components/
  data-entry/
    SearchPanel/
      SearchPanel.tsx
      SearchPanel.Item.tsx
      SearchPanel.Actions.tsx
      SearchPanel.types.ts
      index.ts
```

主组件负责组合，内部子组件职责单一；需要对外暴露时通过统一出口导出。

新增组件时按这个顺序判断：

1. 绑定具体业务领域吗？是则放 `features/{feature}/components/`。
2. 是页面入口吗？是则放 `pages/` 或框架页面目录。
3. 只负责页面结构布局吗？是则放 `layouts/` 或 `components/layout/`。
4. 是最基础 UI 原子组件吗？是则放 `components/ui/`。
5. 用于数据录入吗？是则放 `components/data-entry/`。
6. 用于数据展示吗？是则放 `components/data-display/`。
7. 用于状态反馈吗？是则放 `components/feedback/`。
8. 都不是则放 `components/common/`，并确认它没有绑定具体业务领域。

最重要的边界规则：

- `components/ui/`、`components/common/`、`components/layout/` 不允许依赖 `features/`。
- 业务组件不要放进全局 `components/`；基础组件不要写业务文案、业务枚举或业务接口调用。
- feature 内组件默认只服务当前 feature，不应被其他 feature 直接依赖。
- 跨业务复用组件需要先判断是否仍绑定领域；不绑定领域则上移到 `components/common/`，绑定领域则通过 feature 公开出口或提炼更底层共享组件。

不要使用 `components/features/` 表达业务模块。`components` 是 UI 共享层，`features` 是业务模块层；feature 往往包含组件、Hook、API、store、类型、常量和工具函数。把 feature 放进 `components/` 会造成层级倒置，让业务逻辑混入 UI 目录。推荐关系是：

```txt
app
  -> pages
    -> features
      -> components/ui/common
```

一句话判断：没有业务含义放 `components/ui/`，有语义但无领域绑定放 `components/common/`，绑定业务领域放 `features/{feature}/components/`。

## Feature 组织

复杂业务优先放入 `features/`，按业务领域拆分：

```txt
src/
  features/
    order/
      components/
      constants/
      hooks/
      services/
      stores/
      types/
      utils/
      index.ts
```

原则：

- 一个 feature 代表一个业务领域或稳定能力边界。
- feature 内部优先自包含，业务组件、业务 Hook、业务 API、业务类型和业务常量靠近业务。
- feature 之间避免直接引用内部文件；确需复用时，通过公开出口或上提到共享层。
- 不要把所有业务逻辑堆进 `pages/`，页面应主要负责组合。

## 共享层边界

- `components/` 只放不绑定具体业务领域的共享组件，并按 `ui`、`common`、`layout`、`data-display`、`data-entry`、`feedback` 等职责分层。
- `hooks/` 只放通用逻辑，例如 `useDebounce`、`useBoolean`、`useMediaQuery`。业务 Hook 放 feature 内。
- `utils/` 放无副作用纯函数；不要把业务规则伪装成通用工具。
- `types/` 放全局通用类型；组件 Props 靠近组件，业务实体靠近 feature。
- `constants/` 放全局常量，如路由、存储 key、分页默认值、HTTP 状态。业务状态映射放 feature 内。
- `services/` 放 API 客户端和跨业务服务；业务 API 优先放 feature 内的 `services/`。
- `lib/` 封装第三方库初始化，避免在业务代码里散落 SDK 配置。

## 依赖方向

保持依赖从高层到低层、从业务到共享：

```txt
app
  -> pages/routes
    -> features
      -> shared components/hooks/services/utils/constants/types/lib
```

避免以下依赖：

- `components/` 依赖 `features/`。
- `utils/` 依赖组件、页面或业务模块。
- `constants/` 依赖业务模块。
- feature A 随意引用 feature B 的内部文件。
- `index.ts` 写业务逻辑或制造循环依赖。

`index.ts` 只做模块出口，导出稳定 API：

```ts
export { UserCard } from './UserCard'
export type { UserCardProps } from './UserCard.types'
```

## 命名约定

跟随项目已有约定。没有约定时使用：

- 组件文件：`PascalCase.tsx`
- Hook 文件：`useXxx.ts`
- 工具函数：`camelCase.ts`
- 常量文件：`camelCase.ts`
- 类型文件：`xxx.types.ts`
- 测试文件：`xxx.test.ts` / `xxx.spec.ts`
- CSS Modules：`ComponentName.module.css`

命名应表达职责，不用 `common`、`helper`、`misc` 这类会变成垃圾桶的名字。

## 重构策略

目录重构要降低风险：

1. 先识别当前痛点：文件堆积、跨模块引用、业务逻辑散落、重复工具、常量散落或页面过重。
2. 先建立目标边界，再移动文件。
3. 每次迁移一个 feature 或一个共享层，更新导入路径和模块出口。
4. 保留行为不变，避免把目录迁移和业务改写混在一起。
5. 迁移后运行现有 lint、typecheck、test 和构建命令。

## 桌面端边界

- 主进程：窗口、文件系统、进程和系统集成。
- 预加载层：暴露最小、稳定、可校验的桥接 API。
- 渲染层：只消费桥接接口，不直接依赖 Node 或平台实现。
- 平台适配：集中处理 Windows、macOS、Linux 差异。
