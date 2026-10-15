# 3DMigoto 说明

当前开发主线见 [XXMI 教程](XXMI教程.md)：使用 XXMI Launcher 维护的 GIMI 和 XXMI Tools。以下独立开发包和早期教程保留作历史参考，不用于覆盖现有 E:\GIMI 加载器。

- `3dmigoto_gimi_for_development/`：GIMI 开发运行包。
- `3dmigoto_gimi_for_development/d3dx.ini`：运行配置，目标进程为 `GenshinImpact.exe`，通过 `include_recursive = Mods` 加载 Mod。
- `3dmigoto_gimi_for_development/Mods/`：Mod 配置与资源目录。运行包 README 说明可在游戏中按 F10 重新加载 Mod。
- `3dmigoto_gimi_for_development/ShaderFixes/`：着色器修复与辅助配置。

## 本地教程

- 目录：项目根目录 `Guides/`，保留上游原始文件。
- 来源：https://github.com/SilentNightSound/GI-Model-Importer/tree/main/Guides
- 下载日期：2026-10-12；上游提交：`0a98c8b18e5d6c475cd4855d5c43a9cf1ff586d0`。
- 包含 16 个文件：中英文使用、模型、纹理、特效与排错教程，以及 PDF 和示例 ZIP。下载时逐文件校验大小和 Git blob SHA-1。
- 中文入口：`Guides/CN_UsageInstructions.md`；排错：`Guides/CN_Troubleshooting.md`。
- Markdown 中的外链图片仍需联网；链接到上游目录之外的文件或资源未包含在本地副本中。

## 2026-10-13 去帽示例验收

主 agent 使用 Blender MCP 完成 Mona/MonaCN 索引分析与生成；当前仅索引版本部署到 `E:\GIMI\Mods\MonaNoHat` 后，用户游戏观察确认帽子已正确去除、头发阴影未处理，并认可示例任务完成。此前离线验证与完整缓冲区包失败记录仍按原范围保留，不能混同。

操作与交付见 [莫娜去帽 MCP 实操](莫娜去帽MCP实操.md)，排错方法见 [Mod 加载避坑经验](Mod加载避坑经验.md)。
