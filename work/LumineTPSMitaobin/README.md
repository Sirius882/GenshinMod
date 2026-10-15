# LumineTPS → mitaobin 头脸与裙摆修正候选 v0.4

制作日期：2026-10-14。目标是旧 `E:\GIMI\Mods\LumineTPS\WarfareLumine.ini` 覆盖的 Bangs / Body / Eyes 三套资源，不是普通荧 TravelerGirl。普通荧仍使用第一项目 LumineDeniaRed。

**当前完成的是可供游戏测试的模型替换候选；完整原版物理尚未完成。** 身体、四肢、手指、眼睛及头发已按目标的独立局部编号绑定；裙布暂随骨盆/腿部，没有已验证的 TPS 原版裙摆物理链。v0.1 已在游戏显示模型，但用户报告面部细节缺失、局部过曝、颜色寡淡；v0.2 修正贴图与材质状态，但用户在2026-10-14确认仍有原生脸遮挡/双层脸；v0.3屏蔽独立原生脸的候选配置待游戏复验。

## v0.4 头脸哈希与裙摆绑定修正

运行日志确认当前 TPS 场景实际命中的脸贴图哈希为 `a0bde18c`；v0.3 使用的 `1e92b57a` 未命中，因此本版本把原生脸保存/恢复/跳过规则改到 `a0bde18c`，保留 `match_priority -2 / 2` 的资源身份顺序。

裙摆 `Mitaobin_BodyB_37` 的 2456 个顶点按下腿皮肤 `Mitaobin_BodyB_35` 的接触三角面重算权重，并对运行姿态中进入腿体的顶点做迭代法线方向修正。16 组离线姿态中，待机、走路、准备、后退、侧移、蹲姿、交叉步和跳跃无相交；极端跑步与高抬腿仍有残余相交，不能视为已经加入原版裙布物理或保证所有动作无穿模。最大离线外移约 0.0261。

独立工程 `LumineTPSMitaobin_HeadFace.blend` 仍由主 agent 使用 MCP9877 操作，另一 agent 的 MCP9876 未使用。游戏验收待 F10 重载后由用户观察。

## 文件

- `LumineTPSMitaobin_Bound.blend`：主 agent 通过 Blender MCP 制作的可编辑工程；源 PMX 网格、原源骨架和贴图保留在工程内并隐藏，导出网格使用三套独立数字骨架。
- `LumineTPSMitaobin_HeadFace.blend`：本次独立工程，使用独立 Blender 进程/MCP9877，保留 mitaobin 的实际脸型。
- `HeadFaceValidation.json`：原生脸遮挡修正、目录来源、连续绘制模拟与游戏待验状态。
- `HeadFacePreview.png`：独立 Blender 头脸预览，不是游戏效果。
- `Mod/`：部署候选，完整副本放在 `E:\GIMI\Mods\LumineTPSMitaobin`。
- `Binding.json`：498 条骨骼对应记录、40 个材质网格和五项姿态检查。
- `Validation.json`：实际导出缓冲区检查及未完成范围。
- `OriginalModBackup.json`：原 TPS 包所有文件的 SHA256 清单。
- `Deployment.json`：部署文件、SHA256 一致性和冲突检查。
- `RenderFix.json`：v0.1 失败反馈、v0.2 颜色/alpha 对比与渲染修正记录。
- `Reference/LumineTPS/`：只读参考。Position/Blend 来自用户已安装的第三方包；hash.json 从其 INI 整理。这不是原版游戏骨架提取，也没有把第三方模型/贴图放进候选 Mod。
- `Preview.png`：Blender 外观预览，不是游戏效果。

## 绑定与导出

| 组件 | Position | Blend | Texcoord | 绘制 VB | IB | Palette |
| --- | --- | --- | --- | --- | --- | --- |
| Bangs | b6f1e92d | 2a86c210 | 5e3aa550 | bbab787c | 59ce21c6 | 0..6 |
| Body | 7d932efc | b0ad3b83 | a431544c | b6f55748 | 6f94c5c0 | 0..117 |
| Eyes | 088d69c3 | 55f71eef | 2f19fb2a | cf21b035 | 36f018fc | 0..1 |

保留 Body 的 first index 0/39984、36 字节 Texcoord；Bangs/Eyes 的 Texcoord 为 12 字节。Position/Blend 步长为 40/32 字节。模型在 Blender 中为 Z 向上，导出数据为游戏 Y 向上。左右身体组根据 TPS 实际参考位置对应，禁止用普通荧的 114 组表套用。

主体在源骨骼权重基础上调整到 TPS 身高与手臂姿态，再按解剖部位映射肩、上臂、扭转、肘、腕、手指、躯干、髋、膝和踝。刘海使用 Bangs 独立 0..6，双眼使用 Eyes 0/1，后发映射 Body 已有头发链。多个源发骨合并到有限的游戏骨骼，实际摆动幅度与穿模待验。

未取得 TPS 原版骨骼矩阵。编辑骨架的枢轴根据参考权重分布推定，仅用于预览；游戏运行时仍使用游戏自身矩阵。源模型 660 根骨骼中的裙布链不能凭编号猜测。当前 260 个参与蒙皮的 Dress 源骨骼使用骨盆/腿部回退，**这只实现跟随动作，不等于实现裙摆物理**。后续需要可验证的 TPS 原模型权重/骨骼资料才能完成这一项；不以游戏截图或帧抓取作为继续工作的前提。

原始 PMX 刚体、碰撞体、MMD 物理引擎未导入游戏。脸部 PMX 表情 morph 未接入游戏，Face+、Eye_+、Eye_Hi、Facial、Star 层未导出。九张基础贴图在 v0.2 转为带 mipmap 的 RGBA8 sRGB DDS，以 `-srgb -sepalpha` 保留源 RGB 与零 alpha。原源 PNG 的透明度移到 TexFx 独立红通道遮罩，避免把 PMX 不透明 alpha 当作原模型的发光等着色控制。LightMap 使用保守哑光常量，不是原模型专用 AO/SDF 材质。双面裙布、饰物及原包玻璃 pass 抑制仍需在游戏检查。

## 已完成的检查

- 77,715 个导出顶点、94,854 个三角形、40 个绘制段，R32 索引。
- 独立 palette、有限非负归一化权重、最多四个有效影响、40/32/12或36 的缓冲区长度一致。
- 所有 IB 索引有效，材质区间连续，INI 资源引用和 DDS 文件头有效。
- 右臂、右腿、后发、刘海、单眼的预览骨架联动；复位后顶点偏差为零。不是游戏骨骼矩阵或物理模拟验证。
- 仓库与游戏目录逐文件 SHA256 核对；原 TPS 包全部文件保留。

## 游戏验收与恢复

通过现有 XXMI Launcher 管理的 GIMI 启动游戏，按 F10 重载，观察**旧 LumineTPS 对象**：

1. 是否出现 mitaobin 全身；普通荧是否仍为第一项目模型。
2. 待机、走跑、急停、转身、跳跃时，刘海和后发有无摆动、拉长或甩飞。
3. 肩、肘、手指、髋、膝、脚踝有无错位或左右反转；眼睛是否正常。
4. 脸、透明边缘、裙布背面、花饰有无缺失、重叠、贴图错误。
5. 单独记录裙布当前跟随与穿模；不能把腿部驱动误写为原版裙布物理成功。

用户文字反馈即可，不要求截图或帧抓取。v0.1 游戏渲染失败已记录，完整失败包位于 `E:\GIMI\Mods\DISABLED_LumineTPSMitaobin_v0_1`；v0.2 的原生脸遮挡已由用户确认，保留包位于 `E:\GIMI\Mods\DISABLED_LumineTPSMitaobin_v0_2`；当前 v0.3 未验收。

原包已移到 `E:\GIMI\Mods\DISABLED_LumineTPS`，由 d3dx.ini 的 `exclude_recursive = DISABLED*` 停用。若需恢复，先将候选 `LumineTPSMitaobin` 改名为 `DISABLED_LumineTPSMitaobin` 保留，再将 `DISABLED_LumineTPS` 恢复为 `LumineTPS`，按 F10 重载。不得同时启用这两套 TPS 覆盖。不需要改动 `DISABLED_LumineMod` 或 `LumineDeniaRed`。


## v0.2 渲染修正

- 经像素解码确认，v0.1 Bangs_D 源 RGB 均值约 70/67/69，DDS 却约 142/139/141；新转换保留输入色值。原 TPS 多张 Diffuse alpha 近零，v0.1 近全白；新 Diffuse alpha 精确为零。
- 使用已加载的 GIMI ORFix API，每个材质调用一次 `SetTextures`。保存原绘制的 ps-t0/1/2，在各材质前恢复，防止 `unless_null` 继承上一材质的结果；Eyes 也提供独立 LightMap/NormalMap 引用，仍交由 ORFix 排槽，不猜未知 shader 顺序。
- Alpha_D、Cloth_D 与 Down_Skin 的源透明度改为 TexFx 遮罩 R=255-alpha，G/B/A=0。每个透明材质设置独立 count/offset/base，再调用本机核心 `TexFx\Component`；该入口负责绘制，不能再加同一条 drawindexed。清理 t69/t70 和 TexFx 实例参数。
- Diffuse、透明遮罩和新控制图使用 RGBA8，避免实测 BC7 把 alpha=0 压成 0..4 或污染遮罩控制通道。九张 2048² Diffuse 含 mip 的占用由约48 MiB增加到192 MiB。这是本测试版的明确显存代价。
- 40 个材质绘制段及所有几何/权重缓冲字节保持不变。面部 SDF/AO、完整裙布物理未完成；透明层次与最终面部显示须游戏复验。

资料、API 版本与离线检查见 [渲染修正说明](../../docs/LumineTPS渲染修正.md)。


## v0.3 原生脸遮挡修正

依据新必读踩坑经验，保留 mitaobin PMX 的实际脸型、嘴部、眼白与虹膜。脸部十个 Body 材质有13,494个索引、3,131个导出顶点，独立虹膜1,080个索引，刘海13,602个索引。所有 BUF/IB/DDS 字节与 v0.2 相同，没有改 UV、COLOR、stencil、骨骼和顶点数。

皮肤原生脸候选 `1e92b57a` 来自本机 Texture++ 的 `Character_Girl_Sword_PlayerGirlCostumeCWXR_Tex_Face`，其替换优先级为 -1；它和 TPS 当前残留脸的对应仍未在游戏绘制中确认。**不把目录名称当作已验证的 TPS draw 身份。** 候选仅在当前或上一帧检测到 TPS Position 时启用，避免无条件屏蔽未知角色或借用普通荧 `cdabcf6f`。

匹配列表按 -2 保存原资源引用、-1 外部替换、2 恢复原引用并 skip。未启用隐藏时保留外部贴图的当次显示，在同一已匹配命令列表的 post 恢复原资源，保证后来复用绑定时仍有原哈希；没有 post 重新查找已替换资源。上一帧活动标志用于覆盖脸先于身体绘制的顺序，首次出现可能有一帧尚未隐藏。8种组合、64个连续帧的状态模拟通过，只证明配置机制。

F10重载后切换对象再切回，检查额头、眼鼻、下巴的额外脸壳是否消失；必要时重启清理旧绑定。文字反馈即可。若无效，需要重新核实TPS独立脸身份，不能因此删除 mitaobin 的脸或扩大为共享脸 shader/VB skip。

独立工程：`LumineTPSMitaobin_HeadFace.blend`，Blender进程40800/MCP9877；另一agent端口9876未操作。`LumineTPSMitaobin_Bound.blend`保留，原第三方TPS仍禁用。当前源PMX表情不等于游戏口型、眨眼、SDF/AO或完整裙布物理已经实现。
