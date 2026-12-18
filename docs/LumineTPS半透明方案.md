# LumineTPS 裙布半透明：已验收方案与避坑

2026-10-16，用户对 v0.7.8 明确反馈：**“这个半透明方案很好，记录到文档。”** 这确认的是本次裙布半透明的游戏观感；不扩大为右裙摆形状、全部动作防穿模或所有 HDR 场景均已验收。

成功实现提交：`c98da83`。项目成品位于 `work/LumineTPSMitaobin/Mod`，交付位于 `E:\GIMI\Mods\LumineTPSMitaobin`。目标是 LumineTPS，不能与普通荧 TravelerGirl 混用编号、材质段或哈希。

2026-10-16 的 v0.7.9 曾改为15%透明；2026-11-04按用户要求恢复 **30%透明、70%不透明**，保留v0.7.9的挂件内收及裙面绑定。调整比例须同时修改 `SkirtComposite.hlsl` 的 `SKIRT_OPACITY` 与 `CustomShaderMitaobinSkirtSmooth` 的四个 `blend_factor`，当前均为 `0.7`。本次仅恢复参数、未新增游戏复测；不要改 LightMap/Diffuse alpha，原遮罩仍仅用于完全镂空。

## 2026-12-18 雪地白块修复候选 v0.7.11

12 月 17 日的两张截图中，裙布覆盖身体的部分有粉色纹理，背景为雪地时出现大片白色，植物轮廓也出现在白块里。旧版对整个背景套用角色 RGBM 公式。如果场景像素的 alpha 表示其他材质数据，值为 1 就会把 RGB 放大 20 倍。该条件可在离线测试复现，截图本身无法确定游戏缓冲中的实际数值。

本版在材质 37 绘制前复制 `o3`，绘制后读取同位置的标记。只有前后标记相同且非零、背景最大通道接近 1 时，才对底层应用角色亮度倍率。其余底层直接使用 RGB，仍按 70% 裙布和 30% 底层混合。合成后恢复 `ps-t77/78`。双面绘制、镂空及描边处理沿用上一版。

这是对材质编码的近似判断。跨材质的真实高亮可能变淡，相同标记且满通道的场景像素仍可能误判。用 `tools/Validation/test_tps_skirt_rendering.py` 可复查 6 组角色 HDR 和 18 组场景组合，输出在项目根目录 `temp/`。游戏验收时对比同一裙褶跨过腿部、雪地和草木时的颜色与纹理。下文公式保留为原方案记录。

## 2026-12-18 雪地白块修复候选 v0.7.11

12 月 17 日的两张截图中，裙布覆盖身体的部分有粉色纹理，背景为雪地时出现大片白色，植物轮廓也出现在白块里。旧版对整个背景套用角色 RGBM 公式。如果场景像素的 alpha 表示其他材质数据，值为 1 就会把 RGB 放大 20 倍。该条件可在离线测试复现，截图本身无法确定游戏缓冲中的实际数值。

本版在材质 37 绘制前复制 `o3`，绘制后读取同位置的标记。只有前后标记相同且非零、背景最大通道接近 1 时，才对底层应用角色亮度倍率。其余底层直接使用 RGB，仍按 70% 裙布和 30% 底层混合。合成后恢复 `ps-t77/78`。双面绘制、镂空及描边处理沿用上一版。

这是对材质编码的近似判断。跨材质的真实高亮可能变淡，相同标记且满通道的场景像素仍可能误判。用 `tools/Validation/test_tps_skirt_rendering.py` 可复查 6 组角色 HDR 和 18 组场景组合，输出在项目根目录 `temp/`。游戏验收时对比同一裙褶跨过腿部、雪地和草木时的颜色与纹理。下文公式保留为原方案记录。

## 使用范围

- 仅裙布材质 37：`LumineTPSBodyB.ib` 中 `drawindexed = 13200, 227670, 0`。
- 透明度 30%，即前景不透明度 **0.7**，背景贡献 **0.3**；不是不透明度 0.3。
- 沿用原版像素着色器、贴图和已修复的 ORFix 材质设置，保留其他材质的绘制与 TexFx 状态清理。
- 半透明本身不改几何或绑定；同版右裙摆抬高是独立的几何调整，不是实现透明的前提。

## 成功做法：在原生场景处理之前连续混色

不要把原生中间颜色当作最终屏幕颜色直接叠加，也不要为了透明降低漫反射亮度。让游戏先正常计算裙布着色，再在原生颜色目标上混合，后续场景处理、色调映射和 HDR 输出继续交给游戏。

颜色目标 `o1` 按参考原版字符着色器的 RGBM 方式处理：RGB 存缩放颜色，alpha 存亮度编码，**alpha 不能当透明度，也不能直接参与普通 RGBA 混合**。当前实现为：

```text
decode(p) = p.rgb * max(1, 20 * p.a²)
color = 0.7 * decode(skirt) + 0.3 * decode(background)
peak = max(color.r, color.g, color.b)
encode(color) = float4(color / max(1, peak), sqrt(saturate(peak * 0.05)))
```

`CommandListMitaobinSkirtSmooth` 保存原渲染目标和裙布之前的 `o1`，按原目标描述创建 `R16G16B16A16_FLOAT` 临时层，将裙布原版着色结果写入该层。清空时 alpha 设为 -1，合成时跳过未覆盖像素；这是临时覆盖标记，不是原生亮度或透明度。

`SkirtComposite.hlsl` 从 `t75/t76` 读取裙布层与底层颜色，解码后连续混合、重编码并写回原 `o1`。线性颜色目标 `o2` 的 RGB 使用硬件 70/30 混合，alpha 保留原版输出：

```ini
blend = disable
blend[2] = ADD BLEND_FACTOR INV_BLEND_FACTOR
alpha[2] = ADD ONE ZERO
blend_factor[0] = 0.7
blend_factor[1] = 0.7
blend_factor[2] = 0.7
blend_factor[3] = 0.7
alpha_to_coverage = 0
```

法线及材质分类等其他目标继续由原版写入。结束后恢复渲染目标和占用的纹理槽，避免影响后续材质。复用已安装 TexFx 的 `BackupOutputs/RestoreOutputs`，不是改动全局 TexFx。

裙布原有完全镂空仍由 `ShaderRegexMitaobinSkirtGauze` 和 `t71` 遮罩裁切；30%透明采用连续颜色混合，不靠点阵、棋盘或交错丢弃像素。

## 必须在 Mod 实际绘制时启用

本机 GIMI 的顶点阶段 `CommandListSkin` 会检查 IB 并执行 Mod 的材质绘制；像素阶段 ShaderRegex 的命令可能在此之后才执行。不能先在像素回调里设置一个布尔标记，再要求较早的材质绘制读取它。

v0.7.8 在材质 37 内直接使用已安装 TexFx 的原生颜色目标判断：

```ini
if o4 == 1334.76
run = CommandListMitaobinSkirtSmooth
else
drawindexed = 13200, 227670, 0
endif
```

`1334.76` 是本机 TexFx 资源过滤标识，不是可任意搬用的游戏哈希。移植时核对目标管线、过滤标识和亮度编码；不要覆写 ORFix 的 shader `filter_index`。非颜色绘制仍走原路径。

## 2026-11-05 下表面发黑修复候选（v0.7.10，待游戏反馈）

用户截图显示裙布内侧为大片黑面。裙布几何检查未发现法线与绕序相反或完全重合面，原Diffuse采样也没有对应的纯黑区域；当前怀疑是颜色背面被剔除并露出描边壳，尚无游戏逐绘制证据确认唯一原因。

仅在材质37的 `CustomShaderMitaobinSkirtSmooth` 增加 `cull = none`；此材质遇到本机ORFix标识的描边VS `037730.0/037730.3` 时不绘制。内外面继续走原生着色及30%连续透明，阴影/反射等其他路径保留。代价是已识别通道中的裙布描边线也被移除；未知描边变体和原版背光效果仍待观察。

模型、权重、UV、索引、贴图和合成HLSL逐字节保持。可复用离线检查为 `tools/Validation/test_tps_skirt_rendering.py`，不依赖旧 `.cache`：6组正反绕序HDR软件GPU用例通过，并复现旧单面剔除会漏掉一面颜色。结果见 [下表面修复检查](../work/LumineTPSMitaobin/SkirtUndersideValidation.json)。这次是候选修复，不并入v0.7.8的历史验收。

## 已失败的版本

| 版本 | 用户游戏反馈 | 后续应避免的做法 |
| --- | --- | --- |
| v0.7.5 | 平滑透明，但颜色极鲜艳，HDR 下强烈发光 | 沿用的末端透明叠加路径直接使用中间颜色，未保留原版亮度编码与后处理关系；不能靠压暗贴图掩盖问题。 |
| v0.7.6 | 摩尔纹严重 | 用覆盖点阵模拟透明；细纱纹理与点阵叠加会造成明显图案。 |
| v0.7.7 | 完全不透明 | 依赖较晚像素回调设置的识别标记，并在未启用时回退不透明；严格编码正则也可能拒绝变体。 |
| v0.7.8 | “这个半透明方案很好” | 保留当前连续 RGBM 混合及直接启用方式，作为本模型已验收基线。 |

失败表现来自用户反馈；亮度编码和命令执行顺序有源码及离线回归证据，但没有原生逐绘制追踪，不把所有现象都归为已逐帧证明的唯一原因。

## 证据与后续边界

实现文件：[材质配置](../work/LumineTPSMitaobin/Mod/LumineTPSMitaobin.ini)、[颜色合成着色器](../work/LumineTPSMitaobin/Mod/SkirtComposite.hlsl)。

记录：[透明检查与验收](../work/LumineTPSMitaobin/SkirtTransparencyValidation.json)、[用户验收原文](../work/LumineTPSMitaobin/SkirtTransparencyAcceptance.json)、[部署清单](../work/LumineTPSMitaobin/Deployment.json)。已完成 DXBC 装配、启用时序回归、D3D11 软件 GPU 连续混合/镂空/材质目标保留检查和 21 组线性亮度混合用例；用户反馈补充了本次游戏观感验收。旧检查内 `actual_game_HDR_verified = false` 等字段仍表示当时没有逐场景测量，不因一句观感认可改写历史证据。

这仍是原生延迟管线内的颜色近似，深度和材质分类保留前层裙布，不是完整前向透明、排序透明或新增碰撞。复杂重叠、其他角色/着色器编码以及全部 HDR 场景没有由本次验收覆盖。用户认可后冻结此方案，后续按新反馈定点修改，不主动继续改成功材质。
