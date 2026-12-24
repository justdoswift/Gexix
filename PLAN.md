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

- 模型、主题、字体、动画开关；落盘并重启生效
- 验证：改动写回配置，重启后读回一致

### P6 精修（最后）

- motion / 玻璃 / 主题细节、tooltip、toast、无障碍描述、跨阶段性能回归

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
