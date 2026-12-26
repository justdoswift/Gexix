# Gexix UI 计划

目标：在 Blood 里做出 Gexi 的主体 UI。先主体功能，后精修；不做 Gexi 的全部周边（worktree / PR / 合并 / 跨设备）。

## 已确认的事实（计划的前提）

| 项 | 结论 |
|---|---|
| Blood 可用库 | `pkg/md`（markdown）、`pkg/syntax`（高亮）、`pkg/jsonrpc`、`pkg/diff`、`pkg/ansi`、`pkg/image`、`pkg/ui/terminal`、`pkg/ui/kit`（25 个控件） |
| 数据来源 | Gexi 走 `sweet-go --mode rpc`：JSONL stdin/stdout，事件有 `message_update` / `tool_execution_start` / `checklist` / `agent_end` 等。**UI 消费结构化事件，不解析终端画面** |
| 现有 UI 规模 | ui.go 2182（侧栏）、sweet_app.go 5090（消息流/输入/统计）、drawer.go 2056、settings.go 1969、pane.go 1212 |
| 布局常量 | 侧栏固定 240 宽；pane 标题栏 36pt（Compact 30）；卡片圆角与发丝环见 Gexi DESIGN.md |
| 当前 Gexix 规模 | 43 个 `.blood` 文件约 9,478 行（含测试），`blood test` 173 项全过，`blood check src/` 通过，`src/` lint 零告警，`blood build gexix.main` 成功 |

## 架构

两条通道并存，共用同一个渲染层：

1. **RPC 通道（主体）**：Gexix 自己 spawn `sweet-go --mode rpc`，把 JSONL 事件归约成 `GxSession` 模型，UI 直接画消息流。这是 Gexi 的做法，也是 UI 能和终端分离的前提。
2. **终端通道（后备）**：保留现在已验证的 `ui.terminal` + PTY，用来跑裸 shell 或任何 TUI 程序。

不做的事：不解析终端转义序列去还原「聊天界面」。

## 阶段

### P0 数据层：RPC 客户端与会话模型（已完成，6b86fba）

- `src/rpc.blood`：spawn 子进程、按行读写 JSONL、请求/响应/通知分发（照 Gexi `pi_rpc.go` 的结构抄）
- `src/stream.blood`：`GxTranscript` 模型 —— 消息列表（用户/助手/工具结果）、流式增量累积、工具调用、checklist
- 验证：用一段真实 trace 回放（离线文件），断言解析出的事件序列与字段和 Go 侧一致

### P1 骨架布局（已完成）

- `src/shell.blood`：根 = 侧栏 240 + 画布；画布里 pane 卡片（标题栏 + 终端区）
- 标题栏 chip：标题、路径、分支（统一 22pt 高、圆角 6、悬停才浮出底色 —— 照 DESIGN.md）
- 验证：离屏截图，量尺寸对齐 240 / 36pt / chip 常量（实测侧栏边界 502px = 240pt + 10pt 间隙 + 1pt 边框 @2x）

### P2 会话栏（已完成）

- 项目分组（11.5 tert）、会话行（13 regular、缩进、选中白胶囊、hover 4.5% 墨）
- 新建 / 关闭 / ⋯ 菜单（复用 `ui.kit.menu`）
- 数据来自 Gexi 的 state 文件（只读，先不写）
- 验证：离屏渲染 + 按钮命中测试

### P3 消息流（已完成）

- 角色标签 + 正文、助手 markdown（`pkg/md`）、工具调用块（名称/参数摘要/耗时/错误/结果，不可折叠）、thinking、错误
- 流式增量渲染：按帧合批，别每个 chunk 重排
- 验证：回放长 trace 离屏出图；**同时压测 1 万条消息的滚动帧时间**（别拖到最后）

### P4 输入层（已完成）

- 多行 composer、斜杠命令、@ 提及、附件、发送 / 中断、steer / follow-up 命令
- 验证：注入键盘事件，断言发出的 RPC 请求字段

### P5 设置（已完成）

- 六行为一行：外观、窗格密度、终端字号、动效、侧栏、语言（语言行为 `9ebbd8c` 追加）；⌘, 打开、Esc 关闭、点击行即改并落盘
- 存 Gexix 自己的 `~/Library/Application Support/Gexix/settings.json`，不碰 Gexi 的配置；坏文件回退默认值
- 字号真正驱动机态度量（15pt 时窗口从 1562×978 变 1796×1124）
- 验证：真实窗口点击命中并改写磁盘配置（`pane_style` compact → comfortable）

### 补缺口（完成，e78d989）

- 滚动：消息区用 `View.scroll`，输入行固定在底部；滚轮、裁剪、滚过末尾回弹都由引擎负责
- 长会话：400 轮（800 条消息）绘制 5 帧共 46 ms，单帧约 9.2 ms，低于 60fps 的 16.7 ms 预算，因此**不做虚拟化**，`src/perf_tests.blood` 留作回归护栏
- markdown：`View.text` 不解析 ANSI，所以不用 `md.to_ansi`，改走 `md.parse_events` 的结构化 `Block`，按标题/段落/代码/列表项分派样式，内联标记用 `Inlines.parse` 剥掉
- 缩放：`EV_RESIZE` 交给 `Scene.input_with(ui.Input.Resize)`，由引擎更新视口并触发重排
- 设置页点击：页在 pane 卡片内，窗口坐标要减去 `gutter + 标题栏`，偏移由 `GX_GUTTER`/`GX_TITLEBAR_H`/`GX_SIDEBAR_W` 推导而非硬编码

### P6 精修（完成）

- 动效：`scene.prefer` 原来写死 `.Instant`，设置里的「动效」开关等于没用；现在由 `gx_motion_for(animations)` 决定 Full / Instant
- 无障碍：侧栏每行与设置页每行都用 `View.describe` 标注，屏幕阅读器读整行标题或「标签, 值」；用 `a11y_count` 断言（设置页至少 6 条）
- 侧栏 bug：行标题原来硬编码成 `session N`（行号），P2 解析出的会话标题根本没显示；现在优先用真实标题，为空才回退
- 务实取舍：tooltip 需要 hover 状态 + tick 节拍，而当前是手写事件循环、没有 hover 跟踪，硬接只能得到半成品，因此这一版不做；液态玻璃在后续迭代补上
- 性能回归：`src/perf_tests.blood` 保留 400 轮压测（单帧约 9.2 ms）与滚动裁剪断言

## B 档：Gexi 主体单机完整（已完成）

在 P0–P6 之后按 A（核心可用）/ B（主体单机完整）两档继续推进，均落在 `main`：

| 项 | 提交 | 说明 |
|---|---|---|
| 工具调用块与计划清单 | `8303451` | 归约 `tool_execution_start/end` 与 `checklist`，按顺序画工具块、底部计划面板 |
| RPC 窗口启动 Pi、离屏截屏时机 | `53846ee` | 按 Gexi 方式带 harness 扩展启动，等首个输出落地且回合结束再截屏 |
| Composer 多行、斜杠命令、Esc 中断 | `b522e82` | Shift+Enter 换行，`/compact /new /steer /follow /think /abort`，运行中 Esc 发 `abort` |
| 终端窗口设置页与快捷键联动 | `e5670f1` | `⌘,` 打开、Esc 关闭、点击行生效并落盘；外观/侧栏/动效/字号即时联动 |
| 附件与 @ 提及 | `5d3f3a5` | `/attach <path>`、图片识别 MIME 并 base64 进 `images`、非图片拼进 prompt、`@query` 候选与 Tab 补全 |
| 统计页 | `501a8d1` | 解析 `summary.jsonl`（按 `trace_file` 取最新快照、跳过已关闭空会话），聚合任务/耗时/成本；侧栏菜单「统计」打开 |
| 分屏 | `2e9fa65`、`7b7d0d1`、本迭代 | `⌘D`/`⌘⇧D` 拆分（RPC 窗口独立 `sweet-go --mode rpc` 子进程，终端 PTY 窗口独立 PTY 会话）、`⌘W` 关闭、`⌘[`/`⌘]` 切焦点、`⌘⇧↩` 缩放；支持 3 个以上 pane，任意嵌套布局树递归绘制；终端窗口按 pane 路由输入与重排 PTY |
| 分隔条拖动 | `892bcc8`、`57f4a58` | 按住间隙调整比例（0.15–0.85 夹取），任意层分割节点均可拖 |
| 标题栏拖动换位/吸附 | `f2c391b`、`57f4a58` | 拖到另一 pane 的左右上下边缘重新吸附（对半分割），拖到中部交换位置保槽位尺寸；任意树可拖 |
| 状态持久化 | `4295285` | Gexix 自己的 `~/Library/Application Support/Gexix/state.json`：窗口尺寸、选中会话 |
| 分屏布局持久化 | `3e4f089`、本迭代 | 同目录 `layout.json` 节点表存档：支持任意嵌套树（3+ pane）的方向、比例、焦点、缩放、标题；校验环/越界/深度/节点上限，损坏回退单 pane；兼容旧两 pane 格式 |
| 中英界面切换 | `9ebbd8c` | 设置页新增「语言」行（跟随系统/中文/English），设置、统计、侧栏菜单、对话标签即时切换 |
| 会话搜索浮层 | `1fac28d`、`cd52b47` | `⌘K` 打开，实时过滤会话标题/项目/id，`↑↓` 选择、回车或点击打开、Esc 或点面板外关闭；RPC 与终端窗口共用 |
| 右侧 Files/Changes drawer | `abac5cb` | `⌘⇧E` 开关，右侧 320pt 面板：Changes 读 `git status --porcelain`，Files 读项目目录列表，点击切换标签/选行，Esc 关闭；RPC 与终端窗口共用 |
| 设置项即时重排 | `abac5cb` | Pane style（Compact 30pt / Comfortable 36pt 标题栏）与终端字号点击后立即重排窗口/窗格，并作用于所有分屏 pane |
| 动态文案 i18n | `abac5cb` | 状态栏（已发送、正在中止、窗格已移动/已拆分等）与拖动提示按当前语言中英文切换 |

模块落点：`panes.blood`（分屏树）、`state.blood`（窗口/会话/布局存档）、`i18n.blood`（语言）、`search.blood`（搜索过滤与面板几何）、`transcript_ui.blood`（绘制）、`rpc_window.blood`（多通道事件循环）、`term.blood`（PTY 窗口）。

## 剩余缺口

- 暂无（A/B 档清单已全部落地）。
## Liquid Glass（已支持）

- **设置项「Liquid Glass／液态玻璃」**：设置页第七行，默认开启，开关即时生效并写入 `settings.json`（`liquid_glass`）。
- **窗口级**：`sh.set_glass(gx_glass_knobs(light, enabled))` 使用系统 `NSGlassEffectView`（macOS 26+，旧系统回退 `NSVisualEffectView`），纸色 tint 浅色 42.7%、深色 94.9%，跟随外观切换。
- **样式**：开启时窗口底层与侧栏留空透出原生玻璃；窗格卡片用 `ui.Glass.Surface`（55% 透明纸色）、侧栏选中胶囊用 `ui.Glass.Pill`、搜索浮层用 `Surface + frost 0.6`。关闭时恢复纯色主题。

## 先不做

- 多窗口（分屏已完成，见上）
- worktree / PR / 合并 / 冲突流程
- tailnet 跨设备镜像

## 已知风险

| 风险 | 说明 | 应对 |
|---|---|---|
| Blood pre-alpha | 无兼容保证；`PaneState` 的字体槽位是私有字段，已靠 `mut pane` 绕过 | 锁定 0.0.22，升级单独做一次 |
| markdown 不一致 | Gexi 用 goldmark，Blood 用 `pkg/md`，不会逐像素一致 | 接受行为差异，只对齐观感 |
| 协议漂移 | sweet-go 的 JSONL 字段变了，UI 会静默错位 | P0 的 trace 回放测试当护栏 |
| 长会话性能 | 消息流虚拟滚动是瓶颈 | P3 就压测，不留到最后 |

## 每阶段的交付标准

1. `blood check src/` 通过，`blood lint src/` 为 0 findings
2. 该阶段的行为有 `blood test` 覆盖（纯函数优先：归约、布局计算、命中测试）
3. 有离屏截图或事件断言作为证据
4. 提交前跑完整测试，不留 TODO 半成品
