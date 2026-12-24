# Gexix

用 Blood 重写的 Gexi 终端：一个原生窗口、一个 PTY，里面跑 `sweet`。只适配 Sweet，不做通用终端，也不做其他 UI。

## 现状

已用 Blood 0.0.22 编译通过并验证跑通：

- `blood check src/` 通过，`blood lint src/` 为 0 findings，`blood test src/` 通过
- `blood build gexix.main -o /tmp/gexix` 产出可执行文件（约 2.9 MB）
- 离屏截图验证：Sweet TUI 启动后写入 1158 字节控制序列，画面渲染成 1720×1040 PNG（151 种颜色，底部输入区正常绘制）
- `/bin/echo`、`/bin/sh`、`/usr/bin/env` 等子进程输出都能正确读出并绘制

实现要点：

- 窗口：`ui.Window.open` + `ui.Scene` + `ui.engine.FrameKind`，macOS Metal 后端
- 终端：`ui.terminal.PaneState` + `ui.terminal.view_pane`（VT 解析、选区、查找、IME、滚动来自库）
- PTY：`ui.terminal.LocalSession`（基于 `pkg/pty`，非阻塞读写 + 4 MiB 写队列）
- 输入：`ui.terminal.translate_host_event` 把宿主事件转成 `PaneInput`
- 动作：`PaneAction` 的 SendBytes / ResizePty / CopyText / Paste / Bell / TitleChanged 都已分发

## 用法

```sh
export PATH="$HOME/.blood/bin:$PATH"
blood build gexix.main -o /tmp/gexix

/tmp/gexix                     # 在 $PWD 启动 sweet
/tmp/gexix --dir ~/repo        # 指定工作目录
/tmp/gexix --sweet /path/to/sweet -- --model <name>   # -- 之后的参数原样传给 sweet

# 离屏截图：不打开窗口，渲染一帧后写 PNG
/tmp/gexix --dir ~/repo --shot /tmp/shot.png
```

注意：`std.os.args()` 不含程序名，所以 `parse_args` 从索引 0 开始解析。

## 还没做

- 窗口 resize 后没有按新尺寸重算行列数并同步给 PTY
- IME 预编辑文本还没从 `Window.ime_preedit` 取出传给 `translate_host_event`
- 字体度量仍是 `CellMetrics.default_mono()`，没接真实字体测量（中文与 Nerd Font 图标需要它）
- 没有 `.app` 打包、签名、公证
