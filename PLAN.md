# Gexix UI 计划

目标：在 Blood 里做出 Gexi 的主体 UI。先主体功能，后精修；不做 Gexi 的全部周边（worktree / PR / 合并 / 跨设备）。

## 已确认的事实（计划的前提）

| 项 | 结论 |
|---|---|
| Blood 可用库 | `pkg/md`（markdown）、`pkg/syntax`（高亮）、`pkg/jsonrpc`、`pkg/diff`、`pkg/ansi`、`pkg/image`、`pkg/ui/terminal`、`pkg/ui/kit`（25 个控件） |
| 数据来源 | Gexi 走 `sweet-go --mode rpc`：JSONL stdin/stdout，事件有 `message_update` / `tool_execution_start` / `checklist` / `agent_end` 等。**UI 消费结构化事件，不解析终端画面** |
| 现有 UI 规模 | ui.go 2182（侧栏）、sweet_app.go 5090（消息流/输入/统计）、drawer.go 2056、settings.go 1969、pane.go 1212 |
| 布局常量 | 侧栏固定 240 宽；pane 标题栏 36pt（Compact 30）；卡片圆角与发丝环见 Gexi DESIGN.md |

## 架构

两条通道并存，共用同一个渲染层：

1. **RPC 通道（主体）**：Gexix 自己 spawn `sweet-go --mode rpc`，把 JSONL 事件归约成 `GxSession` 模型，UI 直接画消息流。这是 Gexi 的做法，也是 UI 能和终端分离的前提。
2. **终端通道（后备）**：保留现在已验证的 `ui.terminal` + PTY，用来跑裸 shell 或任何 TUI 程序。

不做的事：不解析终端转义序列去还原「聊天界面」。

## 阶段

### P0 数据层：RPC 客户端与会话模型（已完成，6b86fba）

- `src/rpc.blood`：spawn 子进程、按行读写 JSONL、请求/响应/通知分发（照 Gexi `pi_rpc.go` 的结构抄）
- `src/session.blood`：`GxSession` 模型 —— 消息列表（用户/助手/工具结果）、流式增量累积、checklist、usage、运行状态
- 验证：用一段真实 trace 回放（离线文件），断言解析出的事件序列与字段和 Go 侧一致

### P1 骨架布局（已完成）

- `src/layout.blood`：根 = 侧栏 240 + 画布；画布里 pane 卡片（标题栏 + 终端区）
- 标题栏 chip：标题、路径、分支（统一 22pt 高、圆角 6、悬停才浮出底色 —— 照 DESIGN.md）
- 验证：离屏截图，量尺寸对齐 240 / 36pt / chip 常量（实测侧栏边界 502px = 240pt + 10pt 间隙 + 1pt 边框 @2x）

### P2 会话栏（已完成）

- 项目分组（11.5 tert）、会话行（13 regular、缩进、选中白胶囊、hover 4.5% 墨）
- 新建 / 关闭 / ⋯ 菜单（复用 `ui.kit.menu`）
- 数据来自 Gexi 的 state 文件（只读，先不写）
- 验证：离屏渲染 + 按钮命中测试

### P3 消息流（已完成）

- 用户气泡、助手 markdown（`pkg/md`）、工具调用块（可折叠、显示耗时与状态）、thinking、错误
- 流式增量渲染：按帧合批，别每个 chunk 重排
- 验证：回放长 trace 离屏出图；**同时压测 1 万条消息的滚动帧时间**（别拖到最后）

### P4 输入层（已完成）

- 多行 composer、斜杠命令、@ 提及、附件、发送 / 中断、plan / steer 模式
- 验证：注入键盘事件，断言发出的 RPC 请求字段

### P5 设置（已完成）

- 五行为一行：外观、窗格密度、终端字号、动效、侧栏；⌘, 打开、Esc 关闭、点击行即改并落盘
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
- 务实取舍：tooltip 需要 hover 状态 + tick 节拍，而当前是手写事件循环、没有 hover 跟踪，硬接只能得到半成品，因此这一版不做；玻璃按「先不做」保持纯色
- 性能回归：`src/perf_tests.blood` 保留 400 轮压测（单帧约 9.2 ms）与滚动裁剪断言

## 先不做

- 分屏与多窗口（先单窗口单会话）
- worktree / PR / 合并 / 冲突流程
- tailnet 跨设备镜像
- 液态玻璃的完整还原（先纯色主题，`Style.glass` 风险高）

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
