# Neuvillette → cartethyiaBig

2026-10-16，v0.2 保留源模型比例的游戏观察候选版，替换那维莱特默认服装。v0.1 已被用户反馈为身体变形、阴影错误，验收失败，见 `Versions/v0.1/GameRejection.json`。

## 使用

仓库成品 `Mod/`，交付 `E:\GIMI\Mods\NeuvilletteCartethyiaBig`。按 F10 重载后切换角色。旧包备份 `E:\GIMI\Mods\DISABLED_NeuvilletteCartethyiaBig_v0_1`。冬装未覆盖。

## 修正

- 所有保留顶点严格等于用户源坐标乘以统一比例 0.73，无肩宽、胸腰、腿长或局部骨段拉伸，最大坐标误差 `5.96e-8`。
- 保留源模型 529 个有效骨骼及祖先关节，以那维莱特 116 槽的旋转在源关节位置重建动作矩阵；原生骨段长度、局部平移不传入身体结构。仅使用 GIMI 已支持的计算着色器接口。
- 原 PMX 权重为基础，局部平滑胯部 1,169 个、肘部 262 个导出前顶点的权重；没有移动顶点。短裙承接近腰衣服链，前衣片和后摆承接源骨架根部。
- 清除 10,633 个同位置重复三角形：材质 10/15 为 8,676 个，16/17 为 1,956 个，21 自身为 1 个。保留独有皮肤和饰品，减少深度争用。
- 恢复源逐角点法线。16 张 DDS 和 FabricComposite 着色器保持字节一致，沿用前两个项目的 alpha、镂空及 RGBM 处理。实际阴影是否完全正常待游戏观察。

成品 70,867 个导出顶点、85,977 个三角形、24 个材质段。用户 `Models/` 下 55 个源文件保持不变。

## 编辑与证据

当前工程 `NeuvilletteCartethyiaBig_Natural.blend` 包含隐藏源 PMX、117 个形态键、源骨架、参考网格和 24 个导出网格。数字组对应 `NaturalBinding.json` 源骨骼索引。旧 `NeuvilletteCartethyiaBig_Bound.blend` 和 `Preview_Blender.png` 属于失败 v0.1，不作为当前参考。`Preview_Natural_Blender.png` 是静止编辑预览，不代表游戏着色。

| 文件 | 检查内容 |
| --- | --- |
| Validation.json | 当前检查汇总及限制 |
| NaturalBinding.json | 源位置对应、关节层级、驱动映射、局部权重修正 |
| RetargetValidation.json | 12 组 D3D11 WARP 与独立 CPU 参考对照、关节连续性 |
| NaturalPoseValidation.json | 静止、平移、全身旋转、统一缩放、手臂、腿、头、衣摆、屈肘、屈膝、躯干及任意原生局部平移；最大边长比 1.6871，无超过两倍的边，排除短于 1 mm 的边 |
| NaturalPackageValidation.json | 导出缓冲、索引、权重、材质段、资源引用 |
| EditorValidation.json | 保存重开后的比例、权重、形态键、贴图路径 |
| Deployment.json | 交付逐文件 SHA256、旧包备份、其他 Mod 配置保持 |

`ShaderValidation.json` 和 `TextureValidation.json` 的 v0.1 测试适用于字节未变的材质资源，不作为新增动作适配层证据。旧报告在 `Versions/v0.1/`，旧成品可从 Git `8c6de19` 或停用交付目录恢复。

导出需对 XXMI 新生成缓冲执行一次 `(x,y,z) → (x,z,-y)`，同时转换位置、法线、切线 XYZ，保留切线 W 和索引绕序。不能重复转换成品缓冲。源骨骼编号必须与 SourceRig.buf、SourceRigSkinning.hlsl 配套。

SourceRig.buf 每骨骼四个 float4：源关节/父索引、原生驱动索引、驱动权重、衣服源锚点/原生锚点。计算输出每骨骼三行矩阵，供原生蒙皮阶段读取；绘制后恢复 vs-t0，临时计算槽位也恢复。

## 未验收范围

v0.2 实际游戏绘制、阴影及全部动作尚待用户观察。观察正侧面比例、肩肘膝部、头发重影，以及跑跳、普通攻击、重击水柱、战技和爆发，以文字反馈记录，不要求截图或帧抓取。

源长后摆原本低于脚底，本版保留长度，最低点约低 0.71 米，可能穿地；没有压缩身体或后摆来掩盖。未新增碰撞物理，未接入游戏口型、眨眼和表情。沿用中性 LightMap，未制作完整面部 SDF。半透明披片沿用平均不透明度 0.825，并非逐像素排序透明。
