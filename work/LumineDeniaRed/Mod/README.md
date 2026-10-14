# Lumine → Denia Red（候选 v0.6）

2026-10-14 制作并修正渲染。目标为原 `E:\GIMI\Mods\LumineMod` 使用的 TravelerGirl 资源；不覆盖 `LumineTPS`。

## 当前交付

- 游戏包：`E:\GIMI\Mods\LumineDeniaRed`。
- 仓库副本：`F:\GenshinMod\work\LumineDeniaRed\Mod`。
- 可编辑工程：`LumineDeniaRed_Bound.blend`，内嵌九张预览贴图，包含分材质网格、114 组数字绑定骨架和隐藏的原版参考网格。
- 源素材仍为 `F:\GenshinMod\Models\deniaRed\deniaRed.pmx`；没有修改源 PMX 或 TEX 文件。
- `Binding.json` 保存 536 条实际参与蒙皮的源骨骼对应；`Validation.json` 保存离线检查与游戏验收状态；`Deployment.json` 保存文件部署哈希。

旧包已在 `E:\GIMI\Mods\DISABLED_LumineMod`，由运行配置的 `exclude_recursive = DISABLED*` 排除。测试期间保持禁用。本次修复保留现场的 `DISABLED_LumineTPS` 和 `LumineTPSMitaobin` 状态，未修改它们的配置。

## 绑定与模型处理

主 agent 通过 Blender MCP 导入源 PMX 和 TravelerGirl 参考网格，保留源模型的身体与手指蒙皮结构，将身体关节、手臂角度、腿部与脚部位置对齐到原网格的权重过渡区域，再把蒙皮换为荧的数字骨骼组。

身体和手指使用语义对应；扭转辅助骨与其对应的原版组关联。头发绑定到荧原有头发链，披风与后缎带绑定到原有背部飘带链，裙摆及前链条绑定到原有裙摆链。没有把源 PMX 刚体、碰撞体或 MMD 物理引擎导入游戏。

原参考 TXT 提供顶点权重和骨骼组编号，没有完整骨骼矩阵。因此 Blender 中的骨架枢轴是由权重分布推定的编辑预览骨架，不能冒充提取到的原版完整骨架。运行时使用游戏自己的矩阵。长发、披风与裙摆的源骨骼比荧原有骨骼多，存在多对一绑定；独立摆动自由度不会超过原版骨骼的能力，实际摆动、幅度和穿模必须在游戏中确认。

导出保留原 UV，按 26 个材质分段绘制。九张基础贴图转换为带 mipmap 的 BC7_UNORM_SRGB DDS。基础贴图 Alpha 清零，TexFx 独立遮罩保存源透明度（v0.3 袖口 fur 改为 Alpha>=128 的裁切毛卡，Up 贴图仍使用原透明路径）；输入/输出 sRGB 处理保持一致，避免重复编码。LightMap 使用中性常量 `(0,128,0,0)`，去掉平坦 NormalMap，以 ORFix NNFix 分支绑定；尚未重建 AO、脸部 SDF 与专用材质反射。MMD 眼睛/头发重复高光层和表情贴片层没有导出，脸部 PMX 表情 morph 没有接入游戏。这些是当前候选的外观限制。

## 已完成的检查

- 原目标哈希：Position `8239be13`、Blend `8772fa81`、Texcoord `8d2c7c7c`、绘制 VB `846ff19c`、IB `e7612ed8`。
- 原段落 first index：Head `0`、Body `6915`、Dress `40413`，与旧 LumineMod 一致；v0.3 前刘海从 Head 移到 Body，顶点/权重缓冲不变。
- XXMI Tools 导出：78,588 个顶点、100,062 个三角形、26 个绘制段，R32 索引。
- Position/Blend/Texcoord 长度与 40/32/20 字节步长一致；坐标为游戏 Y 向上。
- 所有导出权重有限、非负、归一化，每顶点最多四个有效组；组编号在 `0..113` 内，实际使用 96 组。
- 全部 IB 索引有效，材质绘制区间连续；所有 INI 文件引用存在，DDS 文件头和尺寸有效。
- 编辑骨架姿态联动检查通过：头发、披风、裙摆和手臂能被对应骨架驱动，姿态复位后回到原位置。此检查不模拟游戏物理。
- 仓库与游戏部署目录逐文件 SHA256 一致。

v0.1 已收到游戏反馈：面部丢失、部分物件过曝、颜色寡淡。v0.2 修复记录见 `RenderFix.md`，通道和 mip 检查见 `RenderValidation.json`。用户确认 v0.2 主体正常，但头脸与袖口绒毛失败；用户进一步确认 v0.3 袖口绒毛正常，头脸仍失败；用户进一步澄清 v0.3 的替换前脸能显示，但被额外错误脸模遮住；v0.4 引入替换前脸消失的回归，已记为失败。v0.5 撤回 v0.4 的头脸状态与 COLOR 改动，新增普通荧独立脸/眼 VB 的两套隐藏规则，并去掉没有足够角色独占证据的脸 LightMap/Shadow skip；v0.6 针对日志确认的 Texture++ 同 hash 覆盖，将 `cdabcf6f` 以更高优先级置空；见 `FaceHideFix.md`、`FaceHideValidation.json`。游戏复测待验收。

## 游戏验收

通过现有 XXMI Launcher 管理的 GIMI 启动游戏，在对应原 LumineMod 的普通荧模型上按 F10 重载。先观察是否完整替换、有无旧模型重叠或贴图错位，再检查：

1. 待机、走跑及急停时，长发、后披风和裙摆是否自然摆动。
2. 跳跃、落地与转身时是否拉伸、甩飞或严重穿模。
3. 普攻、冲刺与抬手时，肩肘、手腕、手指和裙腿是否正常。
4. 面部、毛边、双面披风及远近视角下的材质是否正常。
5. 说话时嘴唇开闭、下巴幅度、牙齿和舌头联动、停说后的闭合是否与原版一致。当前驱动尚未接入，不能勾选通过。

不要求截图或帧抓取才能继续。按动作和部位记录用户观察即可；当前 `Validation.json` 保留 v0.1 失败记录和 v0.2 主体通过/头脸毛边失败与 v0.3 袖口通过/头脸失败、v0.4 前脸回归失败、v0.5 部分去除原生脸及 v0.6 待复测状态。不要把离线通过改写成游戏通过；版本由 Git 管理，用户不要求另留旧候选目录。

## 停用与恢复

若候选出现问题，先将 `E:\GIMI\Mods\LumineDeniaRed` 改名为 `DISABLED_LumineDeniaRed` 暂时停用，然后将 `DISABLED_LumineMod` 恢复为 `LumineMod`，按 F10 重载。两套 TravelerGirl 全模型替换包不能同时启用。恢复时不要改动 LumineTPS。

## 嘴部表情状态

已在可编辑工程恢复源 PMX 的 57 个嘴部形态键及 1,108 个受影响顶点的源对应；详见 `MouthAnimation.md` 和 `MouthBinding.json`。当前游戏候选仍将嘴部绑定到头部组 4，原版每帧面部输入尚未接入，所以说话口型、下巴复刻仍未完成。工程嘴部形态键默认 0（Basis 例外，不是表情通道），不把编辑器表情当作游戏表情已生效。
