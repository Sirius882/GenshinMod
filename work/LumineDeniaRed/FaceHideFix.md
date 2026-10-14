# v0.7 沿用原 mod 的原生脸与表情

2026-10-14，按用户要求改用原 LumineMod 的做法：保留游戏原生脸部网格与动画，仅换脸 Diffuse。原 mod 独立脸段没有 ORFix；ORFix 只用于 Head/Body/Dress。

- 删除 Body 源材质 0、3–11 的 10 个重复脸/眼白/口腔绘制段，14,478 个旧脸索引不再调用；前刘海保持原有绘制。
- 撤下原生脸 Diffuse 和两套 FaceEyes VB 的 skip，脸贴图不再置空。cdabcf6f 以优先级 2 替换 this，即实际匹配的槽位；覆盖 Texture++ 优先级 -1。独立脸无 VB/IB 替换、无 ORFix/NNFix 调用；Face LightMap/Shadow 继续由游戏绑定。
- 荧瞳孔属于普通 Head 网格。恢复官方参考的 251 个顶点、232 个三角形、原 UV 和眼球组 5/6，添加到 Head IB；Denia 图案适配到原版瞳孔 UV，采用原版 LightMap。
- 脸 PNG 保留荧 UV 与 Alpha 语义，适配 Denia 肤色及眉色。未复制他人 mod 的纹理素材。
- 只复用不再引用的旧脸顶点槽位；保留身体/头发/裙装的顶点字节、Body/Dress IB、绘制段与 TexFx/ORFix 调用一致。
- Blender MCP 将原 Denia 脸及嘴部 morph 移到不导出的源集合，并新增原生瞳孔。保存重开后的网格、权重与形态指纹检查通过。

此方案使用荧原生脸型，保留嘴唇、下巴和口腔原生顶点与动态路径，不做 Denia 跨拓扑脸部变形传递。离线索引/权重/资源引用和原生眼顶点对应检查通过；游戏头脸、眨眼、说话和下巴效果仍待用户验收。工程的独立原生动态脸参考缺失，仅影响编辑预览。

原 mod 继续禁用，LumineTPS 配置保持现场状态。资源来源和对应见 NativeFace/Sources.json，本次检查见 FaceHideValidation.json。下文历史描述不代表 v0.7 当前行为。

---

# v0.5–v0.6 历史记录（游戏验收未通过）

2026-10-13，用户通过 `Screenshot 2026_10_13 22_40_39.png` 明确澄清：v0.3 替换模型的脸能够显示，但被另一块错误脸模遮住；v0.4 连替换前脸也不显示。v0.4 已标为游戏验收失败，不能继续将它记录为“待复测”。


## v0.6 改动

2026-10-14，用户反馈 v0.5 已成功去除一部分错误脸，但仍有一块脸壳残留。读取本次实际加载日志后，确认 `cdabcf6f` 同时命中 Texture++ 的 `Character_Girl_Sword_PlayerGirl_Tex_Face` 和本包的 `DeniaOriginalFace`；Texture++ 的规则是 `match_priority = -1`，而原规则只有 `handling = skip`，没有覆盖已经换入的资源。

本版将 `DeniaOriginalFace` 提升到 `match_priority = 2`，加入 `this = null`，并保留 `handling = skip`。这样只清除普通荧原生脸贴图，不改 Denia 的 Body 脸绘制、Position/Blend、三个 IB、袖口 TexFx 或 LumineTPS。

v0.6 后续游戏反馈确认残留几何仅变为深色，该方案失败；资源创建同时命中不足以证明绘制失败的唯一原因。尚未把没有当前帧证据的动态 Face shader 统一 skip，避免再次误删替换模型前脸。
## v0.5 历史改动

- 恢复 v0.3（`0aa47ab`）的头脸提交方式与整份 Texcoord 缓冲。9280 个头脸顶点仅回退 COLOR 四字节，UV 不变。撤回 v0.4 的 11 个 stencil override、Body 槽位快照和历史脸部 VS 检查。未查明这组变化中的哪一项单独造成回归，不把先前的推测写为已证实原因。
- 保留 Denia 脸、眼、口腔和刘海在 Body 中的 11 个材质绘制，以及现有每段无 NormalMap 的 NNFix 调用。它们是几何绘制段；独立原生 FaceHead 纹理覆盖不加入 ORFix/NNFix。
- 新增原生普通荧脸/眼 VB `1362b4b6` 和备用 `a09508d6` 的 `handling=skip`。来源是脸部教程作者链接的哈希表 Lumine 行，两值没有在该表其他角色项重复；尚未经本次游戏绘制确认。通过 VB 匹配补充原有唯一 Face Diffuse `cdabcf6f` 的 skip，覆盖纹理槽位改变或贴图替换后的原生脸绘制。
- 移除脸 LightMap `4e3376db` 和 Shadow `3f396398` 的 skip，以及 `ib=null`。这些辅助贴图并不足以证明当前 draw 只属于普通荧；也不再让它们清空其他绘制的索引绑定。
- 不复制或修改全局 Fix 库。本机 ORFix 0.9.18 和 ORFixAPI 与上游源码在统一换行后相同。Mods/BufferValues 中旧副本以 DISABLED 命名，未另行启用；内置 TexFx 袖口路径保持原样。

主体、袖口、全部 DDS、Position/Blend、三个 IB 与 v0.3/v0.4 保持字节一致。可编辑工程同步恢复 COLOR；57 个嘴部形态键、源顶点对应、权重及网格坐标保持原样。源 PMX 没有修改。原 `LumineMod` 继续禁用，LumineTPS 包没有修改。

## 教程与源码核对

- ORFix 通用教程：<https://gamebanana.com/tuts/19552>。FaceHead 贴图替换使用 `Resource\GIMI\Diffuse/LightMap` 与 `CommandList\GIMI\SetTextures`；不能在独立脸贴图覆盖后机械追加 ORFix/NNFix。该 API 已存在于本机 ORFixAPI，本次隐藏几何不需要替换原脸贴图。
- 脸部模型教程：<https://gamebanana.com/tuts/18672>。脸部动态缓冲与身体分开；改原脸需保留顶点数量与对应，备用脸网格哈希需要另列。
- 原生脸哈希表：<https://docs.google.com/spreadsheets/d/1lUKLg92a3_pmPSIPCCrjYYum3kodA6W_UiLj6CYO7Ac/edit>，Lumine 行 Eyes/Eyes2。当前表没有普通荧 Mouth/Brows 哈希，不套用其他角色的编号。
- Face Modding Tools：<https://github.com/gdsfdg/facemodtools>。源码计算 `animated_position + key_position - base_position`；这是保留原生表情、同一顶点拓扑的位移修改方法，不能直接使重拓扑的 Denia 嘴部自动获得原生口型。
- TexFx 教程：<https://gamebanana.com/tuts/19476>。透明遮罩、发光/泛光分通道处理；本次已接受袖口不做改变。
- 全目录阅读记录：`docs/原神通用教程阅读记录.md`。正文、外链文档和视频占位的覆盖范围分别记录。

## v0.5–v0.6 历史复测与边界

当前是修复候选，没有将离线检查写成游戏通过。F10 重载后，先确认替换前脸重新出现，以及遮挡它的多余脸壳是否消失，再观察正面、侧面、抬头/低头和角色页/普通场景。袖口应保持用户先前接受的效果。

如果仍有残留原生嘴或眉毛，需要经证据确认普通荧的对应 VB/索引范围；当前表里缺少这些条目。无需以新截图或帧抓取作为继续调查的前提。当前仅涵盖原 LumineMod 的普通 TravelerGirl；LumineTPS 未纳入此修复。

说话口型和下巴精准复刻仍未接入游戏。已恢复的源形态键与绑定作为工程数据保留，不能将其误记为运行时表情已经完成。
