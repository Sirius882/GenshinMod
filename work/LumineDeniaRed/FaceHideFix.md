> 2026-10-14 用户游戏反馈“可以了”，v0.8 的 DeniaRed 脸型和原生脸遮挡修复已通过。验收证据见 docs/LumineDeniaRed游戏验收.json。下文“待复测”属于交付当时记录，现以本行验收为准；精准口型/下巴驱动仍未完成。必读总结见 docs/LumineDeniaRed必读踩坑经验.md。

# v0.8 恢复 DeniaRed 脸型与原生脸屏蔽候选

2026-10-14。用户最新 12:00:03 与 12:00:06 游戏图表明 v0.7 的荧原生脸前额穿出 Denia 刘海；同时该版脸型与用户所需 DeniaRed 不符，标为失败。原 LumineMod 只保留原生脸换贴图，无法满足本次几何要求。

## 当前改动

- 恢复 Denia PMX 实际脸、眼睛、眼皮、嘴唇及口腔的 10 个材质绘制，14,478 个索引、3,401 个导出顶点。六个网格缓冲与 Denia 脸版本 8cecf02 完全一致；没有采用 v0.4 的 stencil/COLOR 改动。
- 删除 v0.7 原生虹膜的 696 个附加索引，归还被占用的 251 个 Denia 脸顶点槽位。恢复 Denia Face01_D/Eye1_D，删除原生适配 DDS 与不再使用的 NativeFace/ 产物。
- 原生脸 diffuse cdabcf6f 的低优先级 -2 段保存 ResourceDeniaNativeFaceOriginal = ref this；高优先级 2 段在 Texture++ 的 -1 替换之后执行 this = ref ResourceDeniaNativeFaceOriginal 与 handling = skip。恢复发生在同一次 pre 检查内，不依赖重新查找已换资源的 post。
- 不再把原生 Diffuse 置空，也不使用角色独占性不足的共享 VB skip。使用原资源引用可让后续复用绑定的绘制继续匹配原哈希。
- 身体、头发、裙装、袖口的几何、材质绘制、ORFix NNFix 与 TexFx 配置保持原样。原 LumineMod 保持禁用，TPS 和其他角色配置未改。
- 主 agent 通过 Blender MCP 恢复十个源脸网格到导出集合，移除原生瞳孔，保留全部权重、形态和源顶点对应，保存重开后复核通过。

## 依据与验证边界

XXMI DLL v1.2.2 的 CheckTextureOverrideCommand::run 在一次检查开始时建立匹配列表，再顺序执行；TextureOverrideLess 按 match_priority 升序排列；ref this 保存实际资源及视图。这支持 -2 保存、-1 外部替换、2 恢复再 skip 的顺序。

旧规则在资源被置空/替换后，若下一绘制不重新绑定原资源，就可能不再触发 cdabcf6f 匹配。连续十五次绘制的状态模拟覆盖 Texture++ 开/关、有/无重新绑定及其他资源不受影响的情况，检查通过。这只是源码支持的失效机制，尚未证明是游戏剩余脸壳的唯一原因。INI 资源检查和离线模拟不等于运行时执行。

编辑器正面与侧面预览确认显示 Denia 自己的脸型；游戏重叠屏蔽、脸部光照尚待用户观察。嘴部源形态键已保留，原生跨拓扑嘴部/下巴驱动仍未完成，见 MouthAnimation.md。

F10 重载并切换角色后，观察额头、鼻唇、下巴和刘海是否还出现第二层；必要时重启游戏清理旧资源绑定。用户观察即可，不以新增截图或帧抓取作为继续工作的前提。

## v0.7 失败记录

Git b723d51 保存完整失败包。该版把 Denia 脸移出导出集合，保留原生荧脸并适配 Denia 皮肤/瞳孔图案；虽然保留原生动画路径，但没有满足 Denia 脸型要求，游戏仍有前额遮挡。当前已撤回。旧 NativeFace/ 文件可从该提交恢复，不是当前使用的资源。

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
