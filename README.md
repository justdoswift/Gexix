# Gexix

用 Blood 重写的 Gexi 终端：一个原生窗口、一个 PTY，里面跑 `sweet`。只适配 Sweet，不做通用终端，也不做其他 UI。

## 现状

**尚未编译验证**：本机没有安装 Blood 工具链（`blood`）。代码是对着 Blood 仓库里 `apps/bterm` 与 `pkg/ui/terminal` 的真实 API 写的，装好工具链后需要 `blood check` 逐条修正。

已接好的部分：

- 窗口：`ui.Window.open` + `ui.Scene` + `ui.engine.FrameKind`（macOS Metal 原生窗口）
- 终端：`ui.terminal.PaneState` + `ui.terminal.view_pane`（VT 解析、选区、查找、IME、滚动全部来自库）
- PTY：`ui.terminal.LocalSession`（基于 `pkg/pty`，非阻塞读写 + 4 MiB 写队列）
- 输入：`ui.terminal.translate_host_event` 把宿主事件转成 `PaneInput`
- 动作：`PaneAction` 的 SendBytes / ResizePty / CopyText / Paste / Bell / TitleChanged 都已分发

## 用法

```sh
blood build src/main.blood -o /tmp/gexix
/tmp/gexix
/tmp/gexix --dir ~/Documents/coolweb/Gexi
/tmp/gexix --sweet ~/.local/bin/sweet -- --model openkodo/deepseek-v4.1-flash-1214
```

## 还没做

- 窗口 resize 后没有按新尺寸重算行列数并同步给 PTY（`PaneInput.Resize` 通道已接）
- IME 预编辑文本还没从 `Window.ime_preedit` 取出传给 `translate_host_event`
- 字体度量仍是 `CellMetrics.default_mono()`，没接真实字体测量（中文与 Nerd Font 图标需要它）
- 没有 `.app` 打包、签名、公证
