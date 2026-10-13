# Blender 说明

- 本机版本：Blender 5.2.2 LTS；安装目录：`C:\Program Files\Blender Foundation\Blender 5.2`。
- 可执行文件：`C:\Program Files\Blender Foundation\Blender 5.2\blender.exe`。PowerShell 调用带空格路径时使用 `&`。
- 已安装并保存启用状态的插件：XXMI Tools 1.8.2。插件目录：`C:\Users\qhd\AppData\Roaming\Blender Foundation\Blender\5.2\scripts\addons\XXMITools`。
- 官方安装包保存在 `tools/XXMI/XXMITools_v1.8.2.zip`，SHA-256 为 `ca0872321f62d0b2b90b99a9641c767879565fef84d1ca92f3a9bc3c587462b3`，与发布页面一致。
- 旧版独立 GIMI Blender 插件未安装；避免与 XXMI Tools 同时启用。
- 2026-10-12 已实际启动 Blender，导入莫娜样例，并通过 XXMI Tools 图形面板导出 Mod；当日已关闭。验证范围与操作步骤见 [XXMI 教程](XXMI教程.md)。
- 临时目录为 `F:\GenshinMod\.cache\toolchain`。自动化运行时也应将 `TEMP`、`TMP` 和 Python 字节码缓存指向项目 `.cache/`。
- 2026-10-13 已安装并验证 Blender MCP，Blender 操作优先通过 MCP 执行；安装、连接与验证结果见 [Blender MCP 说明](BlenderMCP说明.md)。

## 2026-10-13 去帽示例验收

主 agent 使用 Blender MCP 完成 Mona/MonaCN 索引分析与生成；当前仅索引版本部署到 `E:\GIMI\Mods\MonaNoHat` 后，用户游戏观察确认帽子已正确去除、头发阴影未处理，并认可示例任务完成。此前离线验证与完整缓冲区包失败记录仍按原范围保留，不能混同。

操作与交付见 [莫娜去帽 MCP 实操](莫娜去帽MCP实操.md)，排错方法见 [Mod 加载避坑经验](Mod加载避坑经验.md)。
