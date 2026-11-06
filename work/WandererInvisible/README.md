# 流浪者隐藏模型

制作日期：2026-11-06。针对用户指定的 `E:\GIMI\Mods\WandererMod` 所替换的流浪者，以 GIMI 原生 `handling = skip` 跳过角色绘制；无需 Blender、空网格、缓冲文件或贴图。

## 安装与恢复

成品配置：`Mod/WandererInvisible.ini`，部署目录：`E:\GIMI\Mods\WandererInvisible`。
旧包完整保留在 `E:\GIMI\Mods\DISABLED_WandererMod`，由当前加载器的 `exclude_recursive = DISABLED*` 排除。二者不要同时启用。

游戏中按 F10 重载，然后切换到其他角色再切回流浪者；仍有旧状态时重启游戏。GIMI 的角色 Mod 开关须处于启用状态。
恢复旧外观：把新目录改名为 `DISABLED_WandererInvisible`，再把 `DISABLED_WandererMod` 改回 `WandererMod`，然后重载。

## 覆盖范围与证据

| 部分 | 匹配资源 | 处理 |
| --- | --- | --- |
| 默认服装的头发、身体、衣服与随身饰件 | 原包身体 IB `6bba515c`，不限制索引段 | 跳过绘制 |
| 独立帽子 | 原包帽子 IB `a16aff98` | 跳过绘制 |
| 原生动态脸部 | 原包脸 Diffuse `ab051bae` | 保存原资源、在 Texture++ 替换后恢复同一引用并跳过绘制 |

不使用原包注释中的旧 IB，不无条件屏蔽与其他角色共享的脸部 shader 或缓冲。脸部保护写法复用已在本项目使用的方案，见 `docs/LumineDeniaRed必读踩坑经验.md`。没有继承原包的显式重绘、ShaderRegex 或资源替换。

本次仅完成配置静态检查、冲突检查与部署校验。默认服装、待机/移动、飞行状态的帽子、动态眼口、描边及地面投影均待用户游戏观察；尚未取得任何游戏验收。其他服装、剧情专用模型，以及独立绘制的武器、风之翼、技能特效、跟随物不在当前匹配范围内。

## 参考

- 用户现场原包 `Wanderer.ini` 是目标与哈希的直接来源；原包文件摘要保存在 `Validation.json`。
- 上游资产表与现场三组资源一致：https://raw.githubusercontent.com/SilentNightSound/GI-Model-Importer-Assets/main/PlayerCharacterData/Wanderer/hash.json
- GIMI 使用指南的 Removing Buffers and Shaders：https://raw.githubusercontent.com/SilentNightSound/GI-Model-Importer/main/Guides/UsageInstructions.md
- Gamebanana 教程目录本次仅返回页面壳，未当作已读教程正文：https://gamebanana.com/tuts/games/8552
