# v0.21 额外硬阴影线排查与单通道修正候选

2026-10-16。用户对比三张 Denia 截图、原版和另一 Mod，指出 Denia 多出一条硬光影分界。口型尝试同时被用户终止；成品删除口型运行资源与 INI 链路，保留静止 Denia 脸和 v0.20 胸前饰结绑定。

## 证据及尚未证实的部分

1. Cloth、Skin、Hair 三张 LightMap 自 v0.2 起均为 `(0,128,0,0)`，是为了先处理过曝的常量占位，并非完成的材质图。G=128 不是“禁用阴影”，会保留方向性材质阴影的明暗阈值。
2. 原先线性写入 Blender 的顶点色，实际导出字节全为 `(255,170,188,41)`。公开 shader 中 R 用于 AO、G 用于过渡宽度；G 偏大会拓宽过渡，不能只凭颜色空间偏差就认定它造成额外硬线。原 LumineMod 也大量使用 G=188。此次保留全部顶点色，避免把另一项未定修复混入。
3. 腿部皮肤材质 22、模型高度 0.18–0.70 m 内，共位置接缝的最大法线差约 0.00619。未找到足以解释沿整条腿分界的明显法线断口。这不排除模型其他局部存在正常硬边或可改进法线，不应把它写成全模型法线均已验证完美。
4. 检查已安装 ORFix NNFix 源码，它按 shader 调整 Diffuse/LightMap 槽位，不负责重建阴影阈值图。材质仍使用 NNFix，未改 ORFix、TexFx 或任何全局配置。
5. HoyoToon 原作者的 Genshin shader 重建把 LightMap G 带入材质阴影函数，随后还有单独环境光计算。其 ramp 公式中，G=128 的阈值约 0.500008；G=255 的阈值为 1，会进入完全受光分支。因此“占位 LightMap 让额外材质卡通阴影叠加到原光照”是当前有源码依据的主要怀疑。

这不是当前游戏像素 shader 的逐指令采集，不能证明截图中的每条分界分别来自哪一次运算。旧 Mod 和原版 LightMap 的 G 通常也在 128 附近，不能断言所有 G=128 都错误；需要结合其原生材质参数、法线与贴图。此版为针对用户现象的单因素候选，运行结果仍须用户观察。

## 实施

三类 LightMap 只将 G 从 128 改为 255，RGBA 为 `(0,255,0,0)`；线性 BC7_UNORM，七层 mip 同步。R/B 保持 0，不引入镜面高光；Alpha 保持 0，不切换阴影/描边材质组。Diffuse RGB 与自发光 Alpha、所有透明遮罩、顶点色、位置/法线/切线、蒙皮权重、UV 和索引均不变。编辑 `.blend` 与用户 Models 源素材不变；此改动不需要 Blender 操作。

口型的三个可执行数据文件 `MouthAnimation.hlsl`、`MouthMap.buf`、`MouthNeutral.buf` 从成品删除；Present、原嘴部识别、复制/计算和动态位置绑定也删除。原生荧脸 -2 保存、2 恢复再 skip 的已验收配置保留。`MouthAnimationValidation.json` 仅记录失败并已终止的实验。

## 检查与限制

- 三张 DDS 的格式、七层 mip、实际解码 RGBA 精确值通过。
- 20,001 个法线点乘样本复算公开 ramp 公式：旧曲线约 0.590914–1，新曲线恒为 1；这是参考公式验证，不是游戏绘制证明。
- 八个保留的 BUF/IB 均与 v0.20 字节相同；26 个逻辑材质区间、绘制/贴图语句、原生脸隐藏、头发 Dress13 计算和胸前饰结绑定保持。
- 所有 INI 文件引用存在，口型无活动引用；仓库成品和部署目录逐文件 SHA256 对齐，结果见 `ShadingValidation.json`、`Deployment.json`。

G=255 会取消该层材质明暗，也可能使模型变平；公开重建中 G>0.8 还会取消部分投影衰减，因此不能保证软投影、自阴影完全保留。没有新增自发光，也没有改曝光，但不代表最终亮度绝对不变。用户 F10 重载后应在原角度查看额外硬线，同时看正常柔和分界是否保留、暗处是否过亮；目前尚无本版游戏验收。不要求新截图或抓帧才能反馈。

## 资料

- LightMap 通道教程：<https://gamebanana.com/tuts/19171>。已读取本机缓存全文；作者明确说明来自实验，不能独立当作当前游戏实现保证。
- 主要代码依据：<https://github.com/Hoyotoon/HoyoToon/blob/main/Shaders/Genshin%20Impact/Includes/HoyoToonGenshin-common.hlsl> 的 `shadow_area_ramp`、`shadow_area_transition`、`shadow_color`、`CalcLighting`，及同目录 `HoyoToonGenshin-program.hlsl` 的参数传递。本次已取原始源码，SHA256 记于检查报告。
- 原有 `RenderFix.md` 为 v0.2 历史记录；其中 G=128 占位不是当前状态。
