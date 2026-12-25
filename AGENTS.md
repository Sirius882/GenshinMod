# 项目说明

这是一个基于 3DMigoto GIMI 的原神模型 Mod 项目。详细文档位于 `docs/`，开始相关任务前查阅对应说明。
AGENTS.md文档要保持尽量简洁，把详细内容写入别的文件放进docs文件夹里。
https://gamebanana.com/tuts/games/8552 是重要的各方面问题教程来源，除了针对特定游戏版本的适配tutorial外，那些通用教程都要在需要时阅读

- [XXMI 教程](docs/XXMI教程.md)
- [3DMigoto 说明](docs/3dmigoto说明.md)
- [Blender 说明](docs/Blender说明.md)
- [旧版 GIMI 教程](Guides/)（历史参考）
- [模型素材](Models/)仅保存用户提供的源素材；制作产物放 [work/](work/)。
- [去帽实操与游戏验收](docs/莫娜去帽MCP实操.md)
- [加载排错与避坑经验](docs/Mod加载避坑经验.md)
- [必读踩坑经验](docs/LumineDeniaRed必读踩坑经验.md)（模型替换、头脸与饰品修复前必读）
- [LumineTPS 半透明已验收方案](docs/LumineTPS半透明方案.md)（连续混色、HDR 亮度与启用顺序）
- [MavuikaLily 火烧头发隐藏排查经验](docs/MavuikaLily火烧头发隐藏排查经验.md)（热重载二分定位、`8b904bb1` 方案与避坑记录）

Blender 操作优先使用 MCP，参阅 [Blender MCP 说明](docs/BlenderMCP说明.md)。所有用 blender 的操作必须由主 agent 完成，不可委派给 subagent

## Git 分支

- 所有 Mod 统一在主分支 `master` 管理，不按 Mod 或任务单独创建分支。
- 如需区分开发与稳定版本，最多额外保留一个共用 `dev` 分支。

## 执行与验收

- 交付目录为 `E:\GIMI\Mods`，这里使用 XXMI Launcher 管理的 GIMI；不可用旧独立包覆盖加载器。交付的mod文件也要在本仓库中留一份，以便git管理。
- 成品仅使用 GIMI 已支持的 Mod 接口，不修改游戏文件、游戏内存或 GIMI DLL，不依赖额外注入器和加载器补丁。制作阶段可使用内置 Hunting/FrameAnalysis，采集后恢复临时设置。
- 临时批量脚本、过程文件放项目根 `.cache/`；可复用工具与成品另存。用户明确豁免需要长期保留的运行日志、原生帧抓取资料，不强制搬入 `.cache/`。
- 离线导出、INI 解析和资源创建匹配均不等于游戏绘制成功；以用户游戏验收记录确认效果。旧教程哈希须有证据，不能只因年代久远判定失效。
- 游戏画面由用户观察反馈；本次不使用游戏截图或帧抓取作为继续工作的前提。逐套记录服装覆盖范围，保留失败包，停用冲突覆盖后再部署。
