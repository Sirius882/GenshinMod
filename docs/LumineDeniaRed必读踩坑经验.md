# LumineDeniaRed 必读踩坑经验

本文件是模型替换、头脸渲染、透明材质和饰品绑定任务的必读记录。2026-10-14 用户对 v0.8 明确反馈“可以了”，确认 DeniaRed 脸型及原生荧脸遮挡修复成功。成功配置提交为 dda7e50；验收见 [LumineDeniaRed游戏验收.json](LumineDeniaRed游戏验收.json)。精准说话口型、下巴驱动和饰品穿模不在此次头脸验收范围内。

## 先确认替换对象与工作边界

- 普通荧 TravelerGirl 和 LumineTPS 是不同模型，不能互换哈希、骨骼编号或配置。
- 本机交付为 XXMI Launcher 管理的 E:\GIMI\Mods\LumineDeniaRed；旧 LumineMod 位于 DISABLED_LumineMod，测试时保持禁用。
- Models/ 仅保存用户源素材；工作产物放 work/；临时脚本、日志和缓存仅放项目根 .cache/。旧候选由 Git 保存，不新增同时启用的候选目录。
- Blender 操作由主 agent 通过 MCP 完成。用户游戏观察是运行验收证据，不以截图或抓帧作为继续工作的前提。

## 最关键：隐藏原生脸时，不能破坏后续匹配的资源身份

Denia 的脸已作为 Body 的十个材质段绘制，但游戏还有独立的原生荧脸。仅替换普通 Head/Body/Dress 不会自动移除它。

现场 Texture++ 的脸贴图覆盖使用哈希 cdabcf6f、优先级 -1，并替换 this。若隐藏规则仅 skip，或者先把 this 置空，后续绘制复用已经替换/置空的绑定时，可能再也匹配不到原哈希。典型现象是“只去掉一部分”，或剩余脸壳变深色。升高 skip 优先级本身不能解决绑定身份丢失。

v0.8 成功配置在同一次绘制前检查中保存、恢复原资源引用，然后跳过原生绘制：

~~~ini
[TextureOverrideDeniaCaptureNativeFace]
hash = cdabcf6f
match_priority = -2
ResourceDeniaNativeFaceOriginal = ref this

[TextureOverrideDeniaOriginalFace]
hash = cdabcf6f
match_priority = 2
this = ref ResourceDeniaNativeFaceOriginal
handling = skip

[ResourceDeniaNativeFaceOriginal]
~~~

执行顺序为 -2 保存原资源、Texture++ -1 替换、2 恢复同一资源并 skip。ref 保留原资源及视图；恢复应在同一次 pre 检查中完成。不能改成依赖重新匹配已换资源的 post，也不能以 copy 生成新资源替代原引用。

XXMI DLL 的 CheckTextureOverrideCommand::run 先取得该次匹配列表，再执行列表；TextureOverrideLess 按优先级升序。连续绘制状态模拟覆盖外部贴图替换开/关、绑定复用和重新绑定，随后由用户游戏反馈确认整套配置有效。没有原生逐绘制追踪，不能据此声称已排除所有其他因素或证明单一根因。

后续修复饰品时保持以上段落完整，不退回 this=null，不重新启用 v0.7 的原生脸贴图替换，不扩大为所有角色共享脸 shader/VB 的无条件 skip。F10 后若仍继承旧绑定，可切换角色再切回；必要时重启游戏。

## 必须使用用户指定的脸部几何

原 LumineMod 保留游戏荧脸，只改脸 Diffuse。照搬这种方案能保留原生表情，但得到的是荧脸型；换成 Denia 配色也不能等同 DeniaRed 脸。

v0.7 曾移除 Denia 自定义脸并恢复原生虹膜，游戏出现明显的秃额穿出刘海，用户明确拒绝。v0.8 恢复实际 Denia PMX 脸、眼睛、眼皮、嘴唇、口腔及原 UV，撤回原生虹膜附加索引和借用的脸顶点槽位。成功包的十个脸材质共 14,478 个索引、3,401 个导出顶点。保持正确脸型的同时，再单独屏蔽原生独立脸。

## 材质修复和几何修复要分开

- v0.1 的高亮发白、颜色寡淡与 Diffuse Alpha 和重复 sRGB 编码有关。用 DirectXTex 的输入/输出 sRGB 与 sepalpha 设置核对 DDS 解码 RGB；基础 Diffuse Alpha 清零。
- 源透明度保存在 TexFx 独立遮罩。袖口绒毛最终采用裁切毛卡，用户在 v0.3 确认正常；每个材质前后清理相关槽位，避免透明状态残留。
- ORFix NNFix 用于没有 NormalMap 的替换材质，按 shader 调整纹理槽。不能用 ORFix 自动补出遗漏的脸部网格、移除第二张脸或产生口型。
- LightMap Alpha 是材质参数，不是透明度。当前中性常量 LightMap 尚未重建真实 AO/SDF，不把这一限制描述为已完成。
- v0.4 修改 COLOR 和 stencil 状态反而造成 Denia 前脸消失，属于失败回归。v0.8 不采用该改动。只凭截图推测模板测试，不足以确认实际深度/模板拒绝。
- 模型 UV、索引、材质段、顶点记录和数量关联紧密。复用旧脸顶点存原生虹膜后，恢复 Denia 脸时必须同时恢复被覆盖的顶点及对应 IB，不能只恢复 drawindexed。

## 版本结果，不能混写成“均已通过”

| 版本 | 用户实际结果 | 后续处理 |
| --- | --- | --- |
| v0.1 | 缺脸、过曝、颜色寡淡 | 修正 Alpha、sRGB、Fix 调用与透明度 |
| v0.2 | 主体正常，头脸和袖口失败 | 修正刘海绘制、虹膜和绒毛 |
| v0.3 | 袖口正常；Denia 前脸可见但被额外脸模挡住 | 保留主体/袖口，继续处理原生脸 |
| v0.4 | 连 Denia 前脸也消失 | 撤回 COLOR/stencil 状态回归 |
| v0.5 | 仅去掉一部分多余脸 | 不把资源匹配当成完整去除 |
| v0.6 | 残留深色脸壳 | 撤回 this=null |
| v0.7 | 荧脸型和秃额覆盖，未满足 Denia 脸型要求 | 撤回原生脸替代方案 |
| v0.8 | 用户确认“可以了”，Denia 脸型和遮挡修复通过 | 冻结成功脸部规则，饰品作为下一项修复 |

失败包、相关源码分析与具体检查分别由 Git 和 work/LumineDeniaRed 内的 RenderFix、HeadFurFix、HeadStateFix、FaceHideFix 及对应 Validation 保存。本表不表示所有场景、动作、服装和未来版本都通过。

## 口型与饰品绑定的继续工作原则

源 PMX 的 57 个嘴部形态键和 1,108 个源顶点对应已经恢复；它们连接的是 Denia PMX 与 Denia 工程。当前游戏仍导出静止脸、绑定整体头组 4，尚未接入原生逐帧嘴唇、下巴、牙齿、舌头和眨眼变形。不能把源形态键存在、静止脸显示或原生荧脸作为精准口型已完成的证据。

贴身饰品必须跟随其实际接触的皮肤或衣服权重。把前胸挂件误绑到后飘带、裙摆物理链，静止图可能合理，动作中仍会滑进身体。仅外移而保留错误物理链也不够。修复时核对完整零件厚度和背侧间隙、接触表面权重及转头/弯腰/扭身姿态；运行时没有新增真实碰撞系统时，不能承诺所有未知动作绝对无穿模。

## 2026-10-14 饰品修复补充

v0.9 将小熊从后飘带 48/49 改为衣服前表面的实际权重，完整外移并检查背侧厚度；将颈胸背链条、脖环和宝石从错误裙摆绑定改为实际皮肤接触点的权重。饰品混在含袖口、发饰的材质网格里，必须按连通零件限定范围，不能整件重绑。源骨骼名称或最近原版顶点不足以证明饰品绑定正确。

对带开口、褶皱的薄片衣料，最近三角面的有符号距离可能误报穿模；应结合双向三角边相交检查和预览。v0.9 的 16 组动作、61 个编辑姿态未发现饰品与参照表面相交，但编辑骨架枢轴来自估计，游戏复测仍待用户反馈。没有新增运行时碰撞系统，不能写成所有动画绝对无穿模。

具体对象范围、权重转移、间隙与验证见 [饰品表面绑定修复](../work/LumineDeniaRed/AccessoryFitFix.md)。保留已经验收的头脸绘制规则，并逐字节检查脸部顶点、索引、UV、贴图和材质调用没有随本项修改而变化。

## 阅读入口

- [加载排错与避坑经验](Mod加载避坑经验.md)
- [Blender MCP 说明](BlenderMCP说明.md)
- [原神通用教程阅读记录](原神通用教程阅读记录.md)
- [项目头脸修复详细记录](../work/LumineDeniaRed/FaceHideFix.md)
- [项目嘴部绑定记录](../work/LumineDeniaRed/MouthAnimation.md)
