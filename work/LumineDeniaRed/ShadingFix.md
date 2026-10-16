# v0.22 阴影管线复查与材质数据校准

2026-10-16。用户确认 v0.21 移除了全部正常阴影，使人物像平面贴画。此方案失败，G=255 已撤回；失败版本由 Git 提交 ad9cb3e 保留。口型按用户要求继续停用。

## 重新核对的渲染链路

现有原生抓取 `E:/GIMI/FrameAnalysis-2026-10-16-123447/log.txt` 的 draw 47 是普通荧 Body：VS `95aa6cdb84eb7b99`、PS `20872172fd23eeed`。NNFix 在此进入 LDX，把 LightMap 放到 ps-t0、Diffuse 放到 ps-t1；ps-t2 保留原生 MetalMap `b0e08915`，ps-t4 仍绑定 ShadowRamp `7eb5b84e`。该渐变哈希也与原版资产清单一致。TexFx 修改透明输出，但这份日志不能当作像素计算逐指令证明。没有取得当前 Body PS 的字节码，ShaderCache 为空。

LightMap G 同时影响材质明暗与部分投影，不能作为删除特定硬线的开关。HoyoToon 和 PrimoToon 的公开重建在 AO 阈值公式上也不完全相同；上一版只复算单个公开函数，不能证明游戏只会删除一条边。

原版普通荧 Body LightMap 有明确的 `(0,128,0,255)` 皮肤区和 `(0,128,0,0)` 衣料区。Alpha 是材质分类，影响渐变行/阴影配色和描边，不是透明度。此前 Denia 所有类别都是 A=0，皮肤实际被当作衣料处理。原版腿部部分是长靴，不能从腿的空间位置直接采样当成皮肤参考。

另一个确定的数据问题是初始 COLOR 用 Blender `.color=(1,.4,.502,.16)` 写入 BYTE_COLOR，经过颜色空间转换后导出成 `(255,170,188,41)`。实际原版头发常用 `(255,102,128,102)`，普通身体皮肤常用 G/B=128/128。数值型渲染参数应经 `.color_srgb` 写入并核对最终字节。本次保留已接受的 R=255、描边 Alpha=41，只校准 G/B；未复制原版描边厚度。

以上确认材质输入未正确适配，但不能据此宣称已定位硬线唯一根因。顶点 G 改变过渡宽度，Alpha 改变材质组；各自对截图硬边的贡献仍须游戏验证。模型腿部法线接缝未发现足够大的断裂，不因此重算法线。不同对象存在双面/硬边，不把这一局部检查扩大为全模型完美。

## 当前交付

- Cloth/Hair 为 `(0,128,0,0)`，Skin 为 `(0,128,0,255)`；线性 BC7、完整 mip。实际脸皮肤材质 11 使用 Skin，其他眼睛、嘴内、睫毛部件保留旧 A=0。
- Body22 同时含皮肤和鞋，新增 LightMapBodySkin：以源 Up01 贴图肤色区域建立 Alpha 遮罩，皮肤 A=255，其他 A=0。仅该绘制段使用，避免将全部鞋面改成皮肤。
- BodySkin 使用 512×512 线性 R8G8B8A8_UNORM、10 层 mip。BC7 首轮压缩使部分低层 mip 的 G 偏到 134，因此改用无损通道格式，逐层核对 RGB 恒为 `(0,128,0)`。
- 全部 78,588 个导出顶点按材质校准 G/B：头发 102/128，其余 128/128。R/A、UV、索引、位置、法线、切线、蒙皮权重、Dress13 头发计算均不改。
- 主 agent 在专用 Blender 进程 32616、端口 9878 同步 COLOR。保存重开后 26 个输出网格颜色通过；29 个网格几何/权重/法线/UV/形态键指纹不变。Models 源素材不改。
- 当前现场 ORFix 为 0.9.19，与旧文档的 0.9.18 不同；按现场版本只读分析，没有覆盖它。GIMI Core/DLL 哈希保持。

## 验证及限制

三套常量图和 BodySkin 图逐 mip 解码验证 G 保持约 128，未进入全亮；INI 引用、draw/NNFix/TexFx 调用不变；7 个非 Texcoord 的 BUF/IB、HairRibbonSkinning.hlsl 字节不变。仓库与现场文件逐一校验。

游戏结果待用户观察，不能将恢复正常阴影等同消除硬边。皮肤 Alpha 会改变阴影和描边色；Body22 的贴图肤色分类可能将鞋上极小的近肤色装饰也归入皮肤。脸仍使用 Body shader，没有构建原生面部 SDF。没有修改或替换游戏 shader、游戏内存、GIMI DLL，没有关闭投影或绕开正常光照。

## 已阅读资料

- GameBanana 16884、19171：LightMap 通道教程；19552：ORFix 应用范围；15405：LightMap Alpha 与描边/阴影；当前本机缓存全文。
- 原版资产作者仓库 `SilentNightSound/GI-Model-Importer-Assets` 的 PlayerCharacterData/TravelerGirl：Body/Dress LightMap、ShadowRamp、VB 与 hash.json。
- `Hoyotoon/HoyoToon` Genshin common/program，及 `festivities/PrimoToon` 的 PrimoToon-main.hlsl：材质分类、顶点颜色、AO、渐变和投影分工。它们是公开重建，不是当前游戏 shader。

详尽数值和文件哈希见 ShadingValidation.json。网页检索工具本轮未返回内容；使用已保存教程和原作者 GitHub 原始资源，不将搜索空结果当作资料已经验证。
