# v0.3 头脸与袖口毛边修复候选

2026-10-13。用户确认 v0.2 主体正常，提供 PNG 与同名 HDR JXR，头部缺刘海、眼睛白块，袖口毛边出现亮白网格/紫色碎点。记录于 Validation.json 和 HeadFurValidation.json。v0.2 对应 Git `b35fd8d`，本次直接覆盖当前部署，不另存旧包。

## 检查结果

通过 Blender MCP 检查源工程与导出：前刘海、虹膜、白眼和袖口毛卡都有网格。采样顶点位置与 UV 对应一致，UV 最大误差为 0，DDS 与部署一致，未发现另一套启用的普通 TravelerGirl 几何覆盖。Blender 启用背面剔除后仍能显示刘海和虹膜，因此不能仅凭截图确定全部问题都由剔除引起。

读取 PNG 原图并裁切头/袖口，JXR 用 DirectXTex 成功解码为 3840x2160 R16G16B16A16_FLOAT。用于观察的 JXR 转 PNG 是裁切后的 SDR 编码，不用于判断绝对 HDR 曝光；主体接受状态来自用户明确反馈。

现场 TexFx 1.0661 代码把辅助 front/back 绘制和基础裁切绘制分开，Component 在 RT 条件命中时会先画辅助 pass，再提交普通绘制。原连续 Alpha 遮罩与此路径可能产生毛边合成异常，但没有运行时日志，不能宣称已经证明某个 x70 值就是根因。保留共享 TexFx 代码和全局配置。

## 当前改动

- 前刘海材质 27 的 24,762 个索引从 Head 改到 Body（新偏移 100,308），在已正常工作的身体 shader 中绘制；位置、UV、权重和索引值不变。Head 现在 52,638 索引，Body 125,070 索引，总三角形不变。
- 虹膜材质 0 移到白眼/脸部材质之后绘制；虹膜与刘海使用局部 `cull=none`，其他材质顺序和剔除保持原状。没有关闭整个眼睛的深度检查。
- 原脸 Diffuse 的停用规则保留，并用原参考 hash.json 的独立脸部 LightMap `4e3376db`、Shadow `3f396398` 作为额外停用标记，设置 `handling=skip` 与 `ib=null`。这样不依赖 Texture++ 改写原 Diffuse 后的纹理引用。哈希来自官方素材库，但尚未由本次游戏帧逐项证明命中。
- 袖口 fur 材质 24 从 TexFx Component 改为单次局部 `cull=none` 裁切绘制，`x70=0`；其源 Alpha >=128 对应遮罩 R=0，其他为255，G/B/A为0。逐层重建二值 mip，DDS 使用线性 R8G8B8A8_UNORM，避免 BC7/连续遮罩中间值触发半透明辅助合成。毛底材质23及其他透明材质不变。
- Blender 工程同步刘海归属和毛边裁切预览，骨骼/顶点不变。主体 Diffuse、LightMap 和 Up 透明遮罩没有重新转换。

当前毛边是裁切毛卡，未保留连续半透明。这是为排除异常合成采用的明确限制；细丝、远处 mip 和背面效果仍需用户确认。

## 使用资料

- 本机 ORFix.ini 0.9.18、TexFx Main.ini 1.0661、TransparencyDriver.ini、DiffusePixelShaderRegex.ini，直接核对各路径；未改共享库。
- TexFx 作者 README：<https://github.com/SinsOfSeven/TexFx>。
- 官方 TravelerGirl 参考哈希：<https://raw.githubusercontent.com/SilentNightSound/GI-Model-Importer-Assets/main/PlayerCharacterData/TravelerGirl/hash.json>。
- 3Dmigoto 源码：<https://github.com/bo3b/3Dmigoto/blob/master/DirectX11/CommandList.cpp> 与 IniHandler.cpp，核对 skip 和 CustomShader 的 raster/depth 状态。使用的 cull 选项在解析器中存在。
- MIMITools 旧 TextureChannelGuide 地址本轮返回 HTTP 404，未将其视为成功读取。

## 已验证和待验收

已验证全部 23 个部署文件与仓库 SHA256 一致，六个 buffers/IB 索引范围有效、26 个材质逻辑绘制保留，总计78,588顶点、100,062三角形。三组顶点缓冲、Dress IB 和主体贴图与 v0.2 字节相同。fur 顶层 DDS 逐像素回读与遮罩一致，各 mip 的 R 为0或255，G/B/A为0。当前配置为4个 TexFx Component 绘制和1个 fur 单次裁切绘制。

按 F10 重载，观察刘海/发际线、虹膜、原脸覆盖和两侧袖口毛边，再检查转头、侧视、背面及远近距离。v0.3 尚未游戏验收，表情系统/SDF 仍未接入。
