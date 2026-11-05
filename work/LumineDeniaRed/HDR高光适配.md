# v0.25 原生 HDR 高光层次适配候选

2026-11-05。用户目标：“反光、高光有亮度层次，保持固有颜色”。本版待游戏验收，不用整体曝光、自发光或固定亮度倍率制造反光。

## 输入与定位

读取用户提供的两张 3840×2160 JXR，DirectXTex 报告原格式为 `R16G16B16A16_FLOAT`。转成 float32 DDS 后按实际 DDS 头部读取：本机 texconv 使用 legacy float FourCC 116，数据从 128 字节开始；不能固定从 DX10 的 148 字节读取，否则会造成通道错位和错误亮度。

使用相同的线性亮度权重 `(0.2126,0.7152,0.0722)` 检查截图。第一张 Denia 上身粗矩形的亮度 P95/P99 约为 1.715/1.961，右侧角色约为 2.979/3.261；第二张原生荧上身约为 2.320/2.600。矩形包含背景与不同光照，不能把这些差值直接作为 Mod 增益，也不能证明所有差异都由材质造成。Denia 区域本身已有超过 1 的像素，说明“完全没有 HDR 数据”不成立；此处不把截图相对线性值直接当作校准尼特。

用户指定的 `C:/1Programmes/jxr_to_png.exe` 也成功输出 PQ PNG，报告第一张 MaxCLL=547、MaxFALL=72。该工具的输出用于辅助核对，不替代原始浮点数据，也不把普通显示的色调映射预览当成 HDR 实机显示。

确定的数据缺口：原 Skin/Hair/Cloth LightMap 实际同为 `(0,128,0,0)`，R/B 全零。原版普通荧 Dress LightMap 的 R/B 存在非零分区。原作者公开 shader 重建 PrimoToon 中，非金属高光条件为 `pow(NdotH, shininess) > 1.03 - B`，强度乘 R；R=0 且 B=0 时该项关闭。本版据此补足材质高光输入。这是可靠的资产差异与实现依据，但尚无当前游戏 PS 逐像素追踪证明其解释全部视觉差异。

## 修改内容

新增五张线性 `R8G8B8A8_UNORM` LightMap：Cloth、Down01、Up01、Hair01、Bangs01。尺寸 1024²，11 级 mip。只改调用 Fix 前的 `ps-t1` 资源，保持 `ps-t0` 的原 Diffuse 和原 ORFix/NNFix 调用。

| 材质 | 高光处理 |
| --- | --- |
| 头发与刘海 | 弱基础高光，源 AONMPB 的 Hi 图局部加强；依然由光照方向决定是否出现 |
| 外衣和裙装 | 较弱衣料高光，浅色缎面稍增强，暖金饰边及青色宝石区域较强 |
| 混合皮肤/鞋/手套的 Up01 | 极弱基础响应，仅暖色饰边加强，避免统一油亮 |
| 脸、眼白、口腔、绒毛及毛底 | 保持原 LightMap；不把它们统一做成发光或高反光 |

暖金/缎面/宝石区域由源 Diffuse 颜色生成平滑遮罩，是本次人工设计的近似材质划分，不是提取到的原作者完整 PBR/粗糙度图。暖色织物与小饰件可能误分，需要游戏观察。宝石不做自发光。

**G=128、A=0 每个像素及每级 mip 均保持；R 最大 192，低于普通金属分支阈值 0.9×255。** 选择原生非金属高光表现饰边，避免在本轮改变金属分支的漫反射、阴影或取用未知 MetalMap。未重建真实金属环境反射，本版不宣称完成物理材质系统。

保留 v0.23 已验收的 Dress 分层与头脸处理，保留 v0.24 的绒毛局部描边候选。v0.24 尚未收到游戏验收，本轮不把它写成已修复。Diffuse RGB/Alpha、顶点色、法线、几何与权重均不改。沿用游戏原生光照与后处理，无新增 ShaderRegex、像素 shader、自发光、曝光或 HDR 全局设置。

## 复现和检查

```powershell
python work/LumineDeniaRed/scripts/build_specular_maps.py
python work/LumineDeniaRed/scripts/validate_specular_maps.py
```

依赖仓库现有 texconv、Python 的 NumPy/Pillow。可复用脚本和 PNG 在 work 内；清空 `.cache` 不影响重建或验证。PNG 的 A 是材质分组，当前为 0；texconv 必须使用 `-sepalpha`，否则生成 mip 时按透明度预乘会清空 RGB，导致远处 G/R/B 失真。

检查覆盖全部 DDS 的格式、通道、mip、PNG 对应，原资产哈希，INI 变更范围和资源引用。另用公开重建的高光公式作简单回归，不能将其称作原生 GPU/游戏 HDR 测试。详情见 `HDRValidation.json`。

游戏验收建议：F10 重载，在原场景转动视角，观察头发和饰边是否产生随光变化的局部亮部、颜色是否保留，检查阴影边界、暗处表现和皮肤是否油亮。静态截图不能证明高光随视角变化，因此尚未验收。

## 研究依据（只读）

- 原作者 PrimoToon，提交 `12d42095035edf879a45b3e7a679a6ab86fc081d`，`PrimoToon-main.hlsl` 的 SPECULAR/METAL/EMISSION 段。
- 普通荧原版资产仓库提交 `2039d16d4b64696098ba53cd69888ce967397be9`，`PlayerCharacterData/TravelerGirl/TravelerGirlDressLightMap.dds`。
- 现场 ORFix/TexFx 输入与当前 Mod。原作者重建不冒充当前游戏原生 shader。

上游地址：`https://github.com/festivities/PrimoToon`、`https://github.com/SilentNightSound/GI-Model-Importer-Assets`。
