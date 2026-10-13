# Blender 说明

- 本机版本：Blender 5.2.2 LTS；安装目录：`C:\Program Files\Blender Foundation\Blender 5.2`。
- 可执行文件：`C:\Program Files\Blender Foundation\Blender 5.2\blender.exe`。PowerShell 调用带空格路径时使用 `&`。
- 已安装并保存启用状态的插件：XXMI Tools 1.8.2。插件目录：`C:\Users\qhd\AppData\Roaming\Blender Foundation\Blender\5.2\scripts\addons\XXMITools`。
- 官方安装包保存在 `tools/XXMI/XXMITools_v1.8.2.zip`，SHA-256 为 `ca0872321f62d0b2b90b99a9641c767879565fef84d1ca92f3a9bc3c587462b3`，与发布页面一致。
- 旧版独立 GIMI Blender 插件未安装；避免与 XXMI Tools 同时启用。
- 2026-10-12 已实际启动 Blender，导入莫娜样例，并通过 XXMI Tools 图形面板导出 Mod；当日已关闭。验证范围与操作步骤见 [XXMI 教程](XXMI教程.md)。
- 临时目录为 `F:\GenshinMod\.cache\toolchain`。自动化运行时也应将 `TEMP`、`TMP` 和 Python 字节码缓存指向项目 `.cache/`。
- 2026-10-13 已安装并验证 Blender MCP，Blender 操作优先通过 MCP 执行；安装、连接与验证结果见 [Blender MCP 说明](BlenderMCP说明.md)。
