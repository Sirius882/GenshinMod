# LumineTPS → mitaobin v0.7.2 右辫根部整体再抬起30°

2026-10-15。已部署，待游戏观察。

保留v0.7.1的平滑弧度，仅将右辫及其末端发带绕右辫根部整体向后上方再旋转30°。根部支点保持原位，整个辫身采用同一刚性旋转，没有新增折线或拉伸；左辫保持原样。

右辫的顶点权重、左右同向飘带运动、变换参数及着色器逻辑保持不变。仅6,052条右辫/末端发带的位置、法线和切线更新；所有索引、UV、贴图及其他部位保持原值。详见RightBraidLiftValidation.json，独立工程为LumineTPSMitaobin_RightBraidLift.blend。

按F10重载后观察跑动、转头和转身。尚未进行本版本游戏动作验收；没有新增人体碰撞，极端动作仍可能穿模。GIMI提示保持关闭。

以下为历史记录，当前右辫姿态以v0.7.2为准。

# LumineTPS → mitaobin v0.7.1 辫子平滑抬起、同向运动

2026-10-15。已部署，待游戏观察。

两侧辫子根部保持原位；从长度约18%处开始逐渐弯起，70%处达到相对原走势抬起30°，后段沿该角度自然延伸。通过旋转中心线切向并积分形成连续曲线，避免直接折弯或拉长；中心线长度比为0.999999987。相关软发带同步变形，保持原有不对称外观。

右辫取消运行时镜像，与左辫共用完全相同的旋转基底和飘带输入，仅保留各自挂点；对应位置相对挂点的摆动方向、幅度和节奏相同。根部仍跟随头组7，原版飘带58–62提供辫身运动。

离线检查通过：9,578条后辫/软发带位置及光照法线、切线更新；全部UV、索引、权重和贴图保持原值，其余部位记录保持原值。五组同向运动计算、着色器编译和六组D3D11 WARP软件执行通过。详见BraidLiftValidation.json和RibbonBraidValidation.json。独立工程为LumineTPSMitaobin_BraidLift.blend。

按F10重载后观察跑动、转头和急转身。尚未进行当前版本游戏动作验收；没有新增头发/人体碰撞系统，极端动作仍可能穿模。若原生蒙皮shader不匹配，会使用旧v0.6.2绑定，此时同向飘带分支不执行。GIMI开发提示继续关闭。

以下为历史记录；当前辫子形状及左右运动以v0.7.1为准。

# LumineTPS → mitaobin v0.7 原版飘带驱动辫子

2026-10-15。待游戏观察。

后辫根部跟随头组7，辫身复用已核对的飘带58–62相对连接71的摆动，右辫在运行时镜像。保留原外观、裙摆高度、头脸规则、UV和贴图。

已通过离线绑定检查、五组镜像计算、HLSL编译和D3D11 WARP软件执行。尚未确认当前游戏实际绘制和动作效果；没有新增头发/人体碰撞。若原生蒙皮shader不匹配，自动使用旧v0.6.2绑定。

按F10重载后观察跑动、转头和转身；GIMI开发提示仍关闭。

以下是v0.6.2历史处理及限制，v0.7启用分支的辫身绑定以本节为准。

# LumineTPS → mitaobin v0.6.2 后发穿身与屏幕提示修正

更新：2026-10-15。用户反馈 v0.6.1 长发进入身体，且 GIMI Quick Start 启动后左上角仍显示红字。反馈截图时间为 11:13:48。

## 当前处理

- 后发从头顶到肩背逐渐增加向后间距，最大 0.035 个模型单位；高度和左右位置不改，头顶、脸前区域保持原形。
- 原生侧发链主要服务于更短、靠前的发束。长辫沿用全部摆幅会向身体内收，因此后侧长发中段保留原动态影响的 25%，末端保留 15%，余量平滑归到头组 7；前侧鬓发保持原动态影响。没有引入颈、身体、裙摆组，也没有新增实时碰撞。
- 发带跟随相同位移；金属发饰按完整小件刚性后移并采用相应接触权重。发花在本次筛选范围内，但位于无位移、头组区域，因此结果保持原值。
- 仅更新游戏包内 Body Position 和 Blend 的相关记录。其余头脸、眼睛、刘海、身体与裙摆记录、全部索引、UV、贴图、INI 保持原字节。光照法线/切线从已接受缓冲经位移变换计算，避免把 Blender 导出中部分明显不同的自定义法线写回游戏。

## 检查

Body 仍为 73,003 个导出顶点；后发/相关饰件修改 20,520 条位置和 21,200 条绑定记录。权重有限、非负、归一化，左右发链没有交叉到对侧。

静止及 ±30°/±45° 五组估算原生发骨支点摆动中，所检查的肩背以下后发边缘与背部、皮肤、衣服、裙子的相交数均为 0；同位置沿深度方向检查后发是否越过身体后表面，也均为 0。测试范围和原始计数见 `HairClearanceValidation.json`。

这是固定身体表面和估算支点的离线检查，不是游戏原生逐帧矩阵、转头/弯腰全动作测试或真实碰撞系统。发梢比 v0.6.1 稳定，实际游戏效果仍待用户观察。

## Quick Start 左上角提示

已核对桌面 `二刺螈/GIMI Quick Start.lnk`：它使用 XXMI Launcher 的 `--nogui --xxmi GIMI`，不是另一套 GIMI。

上轮仅关闭 hunting，截图实际显示的是 INI 解析警告、未识别变量与旧 mod 遗留设置。本轮将启动器的 `Importers.GIMI.Migoto.mute_warnings` 改为 true，同时将 `E:\GIMI\d3dx.ini` 中 `Logging.show_warnings` 改为 0。启动器启动时会由 mute_warnings 重新写入 show_warnings，因此两个位置均处理。hunting 与 verbose_overlay 继续为 0。

只移除 `d3dx_user.ini` 里已停用原 TPS 的 hg、vis 两条遗留设置，其余角色的持久设置保留。其他 mod 的语法错误本次只关闭屏幕显示，没有修改其功能。公开设置记录见 `GIMISettings.json`，未保存完整启动器配置。

依据：XXMI Launcher 官方 `model_importer.py` 中 initialize/update 配置逻辑，Logging.show_warnings 由 mute_warnings 取反写入；XXMI Libs 官方发行说明确认 show_warnings=0 可关闭警告显示。官方来源标识记录在 GIMISettings.json。

## 文件与游戏观察

- `Mod/`：当前仓库交付副本，部署到 `E:\GIMI\Mods\LumineTPSMitaobin`。
- `LumineTPSMitaobin_HairClearance.blend`：当前独立 MCP9877 工程，由主 agent 操作。
- `HairClearanceValidation.json`：本次范围、姿态/后表面检查、二进制保留检查。
- `Binding.json` 的 `hair_clearance_binding`：当前后发处理；旧 hair_fix_binding/mirror_binding 保留历史。
- `HairFixValidation.json`、`MirrorValidation.json`、`SkirtNaturalValidation.json`、`HeadFaceValidation.json`：各阶段历史检查，本次改变后发位置和权重，不再适用旧“所有几何不改”的描述。

原第三方 `E:\GIMI\Mods\DISABLED_LumineTPS` 保持停用；普通荧与其他 agent 的文件不在本次范围。裙摆后侧没有重新抬高，头脸隐藏继续采用已验收的 a0bde18c。

先按 F10 重载模型；左上角已有提示若仍停留，退出游戏后通过 GIMI Quick Start 重新启动。观察站立、跑动与转身时后发和背部的间距。用户文字反馈即可，不要求截图或抓帧。
