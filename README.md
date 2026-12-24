# Gexix

用 Blood 重写的 Gexi 终端：一个原生窗口、一个 PTY，里面跑 `sweet`。只适配 Sweet，不做通用终端，也不做其他 UI。

## 现状

已用 Blood 0.0.22 编译通过并验证跑通：

- `blood check src/` 通过，`blood lint src/` 为 0 findings，`blood test src/` 通过
- `blood build gexix.main -o /tmp/gexix` 产出可执行文件（约 2.9 MB）
- 离屏截图验证：Sweet TUI 写入 1158 字节控制序列，渲染成 1646×992 PNG，底部输入区正常绘制
- `/bin/echo`、`/bin/sh`、`/usr/bin/env` 等子进程输出都能正确读出并绘制
- 字体度量取自宿主真实字体：13pt 等宽面实测 `cell_w=8.036`、`cell_h=17.148`、`scale=2.0`，不再是写死的默认值

实现要点：

- 窗口：`ui.Window.open` + `ui.Scene` + `ui.engine.FrameKind`，macOS Metal 后端；先按估算尺寸隐藏开窗，量到真实单元格后 `set_logical_size` 调成整格再显示
- 终端：`ui.terminal.PaneState` + `ui.terminal.view_pane`（VT 解析、选区、查找、IME、滚动来自库）
- PTY：`ui.terminal.LocalSession`（基于 `pkg/pty`，非阻塞读写 + 4 MiB 写队列）
- 输入：`ui.terminal.translate_host_event` 把宿主事件转成 `PaneInput`
- 动作：`PaneAction` 的 SendBytes / ResizePty / CopyText / Paste / Bell / TitleChanged 都已分发
- 字体：`measure_text("MMMMMMMMMM")` 取字符步进，`font_metrics` 取 ascent/descent 算行高，`window_display().scale × ui_scale()` 得缩放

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

- IME 预编辑文本还没从 `Window.ime_preedit` 取出传给 `translate_host_event`
- 字体族回退链没做：中文与 Nerd Font 图标现在依赖系统默认回退，没显式绑定仓耳今楷 / PingFang / Nerd Font
- 没有 `.app` 打包、签名、公证
