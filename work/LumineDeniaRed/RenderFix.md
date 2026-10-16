> 2026-10-16：以下为 v0.2 历史记录。v0.21 已将占位 LightMap G=128 改为 255，试验消除额外硬阴影层；详情见 ShadingFix.md，游戏效果待验收。

# LumineDeniaRed v0.2 渲染修复

2026-10-13。用户提供的 v0.1 游戏画面显示脸部缺失、裙子高亮发白及颜色寡淡。v0.1 为 Git 提交 `38afcfa`，v0.2 覆盖同一部署目录。用户要求旧版本只由 Git 管理。

## 定位与处理

1. **自发光通道错误**：v0.1 把源 PNG 的 MMD 不透明度直接写进游戏 Diffuse Alpha，多数接近 255。当前基础贴图 Alpha 在所有 mip 层清零，没有省略 Alpha。
2. **颜色重复 sRGB 编码**：旧 DDS 的刘海绿色均值约 213，源 PNG 约 171。改用 texconv `-srgb -sepalpha` 保持输入/输出 sRGB 一致，保留 RGB，以 DDS 解码结果与源 RGB 对比。BC7 压缩后每通道平均绝对误差最大约 0.57/255。
3. **纹理槽位和 NormalMap**：去掉候选自造的平坦法线占位，26 个材质逐次设置 `ps-t0=Diffuse`、`ps-t1=LightMap`，调用 `CommandList\global\ORFix\NNFix`，由现有 ORFix 0.9.18 按绘制 shader 调整槽位。
4. **透明度分离**：Fur_D2 与 Up01_D 的源透明度转为 TexFx 遮罩，R=`255-源Alpha`、G/B/A=0，线性 BC7_UNORM；用于材质 20、21、22、24、29，以内置 TexFx 1.0661 的 `Component` 绘制。每个材质先清空 ps-t69/70，透明材质结束后再清空 ps-t69，避免污染随后材质。
5. **原生独立脸部绘制**：Denia 脸和眼已在 Body 材质 0、3–11 中，但 v0.1 没有停止原生独立脸部绘制。增加原脸 Diffuse 哈希 `cdabcf6f` 的 `handling=skip`，优先级 1 高于现场 Texture++ 的 -1。针对可能的原脸覆盖；是否完全解释截图中的缺脸仍待用户复测。
6. **LightMap**：原常量 G=180 偏亮，Hair 使用 Alpha=255 的另一参数组。暂以 `(0,128,0,0)` 保守占位，取消未经设计的高光强度。LightMap Alpha 是材质参数分组，不能解释成透明度；真实 AO、SDF 和分材质高光未重建。

## 资料依据

- ORFix 源码及使用说明：<https://github.com/leotorrez/LeoTools/blob/main/releases/ORFix.ini>；<https://github.com/leotorrez/LeoTools/blob/main/guides/ORFixGuide.md>。源码提供不使用 NormalMap 的 NNFix 入口。
- TexFx 原作者 README：<https://github.com/SinsOfSeven/TexFx>。ps-t69 R 控制透明，G/B 分别控制自发光及 bloom，A 控制 HSV；本包只写透明，其他通道为零。使用 Component API 的三个索引参数。
- 常见渲染问题：<https://leotorrez.github.io/modding/guides/troubleshooting>。发光异常需检查贴图 Alpha，透明模型需适当透明绘制，ORFix 要区分 NormalMap。
- 贴图通道参考：<https://starbobis.github.io/MIMITools/games/gimi/TextureChannelGuide/TextureChannelGuide.html>。用于理解 LightMap 阈值、高光与材质分组。
- DirectXTex texconv：<https://github.com/microsoft/DirectXTex/wiki/Texconv>。用于输入/输出颜色空间和独立 Alpha mip 生成。

GIMI 已包含 ORFix/TexFx，未安装重复副本或改全局设置。现场 d3d11_log.txt 为零字节，无法确认运行时调用；不能据此声称 SetTextures 被优化掉或确认无运行错误。

## 检查与复测

- 九张基础 DDS 每层 mip Alpha 精确为零；顶层 RGB 与源贴图比较通过。
- 两张透明遮罩所有 mip 层 G/B/A 为零；顶层 R 与反转源不透明度比较通过。
- 三张 LightMap 通道值和 DDS 格式验证通过；26 个逻辑绘制区间保持顺序，5 个由 TexFx Component 提交。
- 六个顶点/索引缓冲 SHA256 与 v0.1 一致，源 TEX 未修改。
- INI 文件引用存在；仓库与部署 23 个文件 SHA256 一致；旧 LumineMod 继续禁用，本任务未修改 LumineTPS 相关配置。最后复核发现 LumineTPSMitaobin.ini 已被外部更新，保留新内容；部署时点和外部更改哈希见 JSON 记录。

按 F10 重载后观察脸、眼、裙子、腿、头发颜色与曝光，再看毛边及手套/鞋边透明度和远近 mip 表现。游戏效果待用户观察，不要求新截图或帧抓取。脸目前用身体材质绘制，未接入原版表情/SDF shader。截图左上角 PaimonMod/merged.ini 报错未在本次处理。

用户要求删除旧候选目录；自动审批拦截删除操作，理由仅为 blocked by policy，因此 `E:\GIMI\Mods\DISABLED_LumineDeniaRed_v0.1_RenderFailed` 仍在且禁用。版本依据为 Git，不依赖该目录。
