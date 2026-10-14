# v0.4 头脸绘制状态修复候选（游戏验收失败）

用户 22:40:39 截图及反馈确认：此前替换模型前脸能够显示，被多余脸模遮住；v0.4 连替换前脸都不显示，属于回归。v0.5 已撤回本页的头脸状态和 COLOR 改动，保留本页作为失败记录；见 `FaceHideFix.md`。

2026-10-13，用户用 21:40:21 与 21:40:32 两张图确认袖口绒毛正常，但头脸仍错误。v0.3 袖口标为通过；头脸未通过。v0.3 的 Git 为 `0aa47ab`，本次直接覆盖部署。

## 证据与判断

- v0.3 只为虹膜/刘海设置 `cull=none`。3Dmigoto 的 CustomShader 默认不修改 VS/PS 或 depth/stencil，因此仅关闭背面剔除不能排除模板测试拒绝。这个事实来自源码；本次没有捕获游戏当帧 DSV/stencil，实际是否正由该条件拒绝仍未证明。
- 顶点 COLOR 确有数值偏差。源脚本向 Blender 的线性 `.color` 写入 `(1,.4,.502,.16)`，BYTE_COLOR 颜色空间转换后，XXMI Tools 通过旧 vertex_colors API 导出的字节是 `(255,170,188,41)`。原生 hair 参考常见值为 `(255,102,128,102)`，脸/眼为 `(255,128,128,0)`。这不是 Diffuse 贴图颜色；应当按原始 UNORM shader 数据写入。通过 `.color_srgb` 设置后，再读取实际导出器使用的 vertex_colors API 验证，获得预期字节。
- 虹膜和刘海范围都在 Body IB 内，没有越界，UV 已在前轮证实对应。没有继续更换纹理或重新蒙皮。

## 改动范围

1. 仅改变头脸/眼/前刘海11个材质涉及的9,280顶点的 COLOR 四字节。每顶点UV的16字节完全不变；其余69,308顶点的20字节记录完全不变。脸/眼设为 `(255,128,128,0)`，刘海为 `(255,102,128,102)`，Blender 工程同步。
2. 11个头脸绘制使用局部 `depth_stencil_state_merge=true`、`stencil_enable=false`，保持原来的深度比较、深度写入和其他状态。虹膜/刘海增加 `rasterizer_state_merge=true`，只改变剔除。没有关闭深度测试，也没有把 depth function 改为 always。
3. Body 段入口保存原生 ps-t0..3；每个头脸材质绑定前恢复原槽位，再执行该材质的 NNFix，避免上一材质的纹理残留影响这11次绘制。已接受的身体与袖口材质语句原样保留。
4. 参考素材的脸部 VS `3253ba6720db7979` 增加显式 ps-t0..4 的 checktextureoverride，使已存在的普通荧脸部纹理哈希停用规则能在该 shader 上被检查。没有对所有角色的 face shader 统一 skip；该历史哈希在当前游戏是否命中仍待复测。
5. 部署目录内后来出现的旧 v0.1 README.md/Validation.json 在本次同步为当前版本，防止旧元数据误导判断。

袖口毛卡段、fur DDS、全部 Diffuse/LightMap、Position/Blend、三个 IB 保持 v0.3 字节一致。原 LumineMod 继续禁用，LumineTPS 配置未处理。

## 资料与验证边界

本机 XXMI Tools 1.8.2 的 export_ops.py（COLOR读取）、3Dmigoto 原始 IniHandler.cpp（merge与mask解析）及 CommandList.cpp（状态设置和恢复）已读取。上游源码：<https://github.com/bo3b/3Dmigoto/blob/master/DirectX11/IniHandler.cpp>，<https://github.com/bo3b/3Dmigoto/blob/master/DirectX11/CommandList.cpp>。脸部资源哈希来自仓库保存的官方 TravelerGirl hash.json：<https://raw.githubusercontent.com/SilentNightSound/GI-Model-Importer-Assets/main/PlayerCharacterData/TravelerGirl/hash.json>。

静态证据证明颜色值偏差与局部状态语义，不证明它们一定解释当前截图。未找到运行时优化导致漏绘的证据，不将 NNFix/SetTextures 的优化问题写成已确认原因。

F10重载后查看刘海、虹膜、整块面部覆盖，并转动到侧面。需要用户游戏反馈确认 v0.4；继续保留主体/袖口通过记录。面部表情/SDF未接入，模板关闭可能影响面部特殊遮罩，侧视和转头是本次重要复测范围。
