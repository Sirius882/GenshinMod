# LumineTPS mitaobin 渲染修正记录

日期：2026-10-13，候选 v0.2。目标为第二项目 TPS，不是普通荧。用户提供的 v0.1 游戏截图显示面部细节缺失、部分组件过曝和颜色寡淡；不能用离线检查将本次记录改写为游戏成功。

## 已读资料及本机核对

- [ORFix 作者指南](https://github.com/leotorrez/LeoTools/blob/main/guides/ORFixGuide.md)：含 Normal 与不含 Normal 的组件分别处理，不能盲目重复增加 ORFix。
- [TexFx 作者 README](https://github.com/SinsOfSeven/TexFx)：t69 的 R 控制透明/丢弃，G 控制发光，B 控制 Bloom，A 控制 HSV；零遮罩不增加效果。
- [TexFx Main](https://github.com/SinsOfSeven/TexFx/blob/main/Main.ini) 与 [TransparencyDriver](https://github.com/SinsOfSeven/TexFx/blob/main/hic_sunt_dracones/TransparencyDriver.ini)：核对实际 Component 绘制实现，分材质设 _1/_2/_3，由 Component 自身发出索引绘制。
- [DirectXTex texconv](https://github.com/microsoft/DirectXTex/wiki/Texconv)：-srgb 指定输入/输出颜色空间，-sepalpha 在生成 mip 时将 alpha 和 RGB 分开。

本机 d3dx.ini 加载 Core/GIMI/main.ini，再加载 Libraries/Includes.ini。核心 ORFix=0.9.18、TexFx=1.0661 均已启用；Mods/TexFx-main 的 DISABLED 入口不是当前运行入口，未额外启用另一套核心。

GIMI SetTextures 通过 GIMIReference/FixLogic/Clear 已调用 ORFix；Clear 会清空抽象 GIMI 引用，但不恢复所有实际纹理槽。每个材质先恢复该组件的原 ps-t0/1/2，随后提供自己的 Diffuse/LightMap/NormalMap，并交由核心按 shader 重排。Eyes 未取得实际 shader hash，没有强行覆盖成猜测的槽位顺序。

本机核心缺少旧 README 的完整 ComponentFriendlyBuiltinShaders 栈。本次使用实际 Main.ini 中的基础 Component：DiffuseSecondDraw → DrawFromVars → ClearDrawArgs，依赖已内置的 TransparencyDriver 和 Regex，不使用缺失的独立 Component shader。是否命中 TPS 透明绘制锚点仍须游戏复验。

## 已确认的本地问题与修正

1. v0.1 转换没有声明输入 sRGB，导致 RGB 再次 gamma 编码。Bangs_D 源均值约70/67/69，而旧 DDS 约142/139/141；Hair_D 源约62/56/59，而旧 DDS 约132/127/130。v0.2 的九张 Diffuse 使用 -srgb，逐像素检查 RGB 平均误差为0/255。
2. 源 PNG 的 PMX alpha 表示透明度；原 TPS Diffuse alpha 近零，不应直接使用大面积255的源 alpha。v0.2 Diffuse alpha 为0，透明度单独写入 TexFx 遮罩，G/B/A 精确为0。
3. GPU BC7 压缩实测把零 alpha 变成0..4。v0.2 使用 RGBA8 DDS，保留零 alpha 和数据通道。Alpha_D、Cloth_D、Down_Skin 共3张源图需要独立透明遮罩，应用到7个绘制段。全部 Diffuse 格式为 R8G8B8A8_UNORM_SRGB，遮罩/控制图为 R8G8B8A8_UNORM，均带 mip。
4. LightMap 改为保守哑光常量(0,128,0,0)，增加独立 Face 资源和头部零 alpha 平面 Normal。此处是风险较小的测试材质，尚非真实面部 SDF/AO 重建。
5. UV 通过主 agent Blender MCP 与输出三角形逐项核对，Bangs、Face、Eyes 为 u/1-v 约定一致，没有用翻转 UV 掩盖颜色和材质问题。

上述纹理修正能消除已测得的转换错误；原生 alpha 在未知 TPS shader 中具体采用发光、脸红或其他控制尚无运行时跟踪，因此不能断言已经定位所有面部缺失原因。

## 部署与验收

仓库：work/LumineTPSMitaobin/Mod。游戏目录：E:\GIMI\Mods\LumineTPSMitaobin。
原第三方 TPS：E:\GIMI\Mods\DISABLED_LumineTPS，继续停用。
失败 v0.1：E:\GIMI\Mods\DISABLED_LumineTPSMitaobin_v0_1，保留完整文件和历史 hashes。

RenderFix.json 记录九张颜色误差、控制通道检查、材质绘制次数和游戏待验状态；Deployment.json 记录部署 hashes。40 个材质段、几何和绑定均保持，普通荧第一项目独立工作不在本修正写入范围。

按 F10 重载后优先复验脸和眼睛、刘海/后发、服饰颜色及透明饰物。文字反馈即可，不要求截图/抓帧。最终游戏渲染尚未确认。

代价与限制：九张 Diffuse 含 mip 约192 MiB，比 BC7 多约144 MiB；当前 LightMap 未重建原生 AO/SDF，裙布完整原版物理仍未实现。
