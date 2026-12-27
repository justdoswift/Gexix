# Gexix

用 Blood 重写的 Gexi 终端：一个原生窗口、一个 PTY，里面跑 `sweet-blood`（Sweet TUI + pi-blood 运行时）。只适配 Sweet，不做通用终端，也不做其他 UI。

## 现状

已用 Blood 0.0.22 编译通过并验证跑通：

- `blood check src/` 通过，`blood lint src/` 为 0 findings，`blood test src/` 通过
- `blood build gexix.main -o /tmp/gexix` 产出可执行文件（约 2.9 MB）
- 离屏截图验证：Sweet TUI 渲染成 1562×978 PNG，底部输入区正常绘制
- `/bin/echo`、`/bin/sh`、`/usr/bin/env` 等子进程输出都能正确读出并绘制，中文也能画

实现要点：

- 窗口：`ui.Window.open` + `ui.Scene` + `ui.engine.FrameKind`，macOS Metal 后端；先按估算尺寸隐藏开窗，量到真实单元格后 `set_logical_size` 调成整格再显示
- 终端：`ui.terminal.PaneState` + `ui.terminal.view_pane`（VT 解析、选区、查找、IME、滚动来自库）
- PTY：`ui.terminal.LocalSession`（基于 `pkg/pty`，非阻塞读写 + 4 MiB 写队列）
- 输入：`ui.terminal.translate_host_event` 把宿主事件转成 `PaneInput`
- 动作：`PaneAction` 的 SendBytes / ResizePty / CopyText / Paste / Bell / TitleChanged 都已分发
- 字体：先绑定 Nerd Font 槽位（CaskaydiaCove Nerd Font，回退到 JetBrains Mono / Menlo / SF Mono），再用绑定面测量 `cell_w` 与行高；中文与图标因此有确定的回退面
- IME：`EV_PREEDIT` / `EV_COMMIT` 时从 `Window.ime_preedit` / `Window.ime_commit` 取文本，交给 `translate_host_event`，中文输入法的预编辑才会显示

## 用法

```sh
export PATH="$HOME/.blood/bin:$PATH"
blood build gexix.main -o /tmp/gexix

/tmp/gexix                     # 在 $PWD 启动 sweet-blood
/tmp/gexix --dir ~/repo        # 指定工作目录
/tmp/gexix --sweet /path/to/sweet-blood -- --model <name>   # -- 之后的参数原样传给 sweet-blood

# 离屏截图：不打开窗口，渲染一帧后写 PNG
/tmp/gexix --dir ~/repo --shot /tmp/shot.png
```

注意：`std.os.args()` 不含程序名，所以 `parse_args` 从索引 0 开始解析。

## 还没做

- 没有 `.app` 打包、签名、公证
- 中文回退只靠绑定面的系统回退，没显式挂仓耳今楷（Gexi 现有设计里的中文字体）

