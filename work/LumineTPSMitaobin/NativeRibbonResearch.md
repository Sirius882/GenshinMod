# 原版飘带绑定资料与 v0.7 辫子驱动

2026-10-15。已补齐同一 LumineTPS 目标的飘带数字组与参考顶点权重；v0.7 是待游戏观察的运行候选，不代表已经消除穿模。

## 找到的资料

GameBanana 作者 JustaModder4fun 的 `(New Skin) Slightly Thiccer Lumine`（mod 536070）明确包含 FPS 模式的新荧皮肤。通过作者页面的官方 API 取得 `luminefpsskinthiccmod.zip`（文件 1783060）。下载后 MD5 为 `46c65e5e164867da30ef0afe1981a4bd`，与 API 提供值一致。未运行包内程序，未将第三方 mod 安装到交付目录。

该包有保留披风、去披风、去裙和两者都去除的版本。MainPosition `7d932efc`、MainBlend `b0ad3b83`、MainIB `6f94c5c0`，以及 Bangs/Eyes 的位置和绑定哈希均与当前 TPS 目标一致。名称 Main 与当前工程 Body 不影响这些已核对的目标资源身份。

保留披风版有 30,129 个 Main 顶点；去披风版有 27,221 个。两者对比移除 2,908 条位置记录。去披风版没有使用 58–62 和 71 号组；保留版相应区域位于单侧肩后，58–62 的加权高度从上到下递减。

用户 PMX 的第 35 号飘带材质全部 867 个顶点，都能与该兼容目标参考按 UV 对应，最大 UV 距离约 `6.80e-7`。PMX 转换到参考坐标时约为缩放 0.078 并反射 X、Z，UV 为 `u, 1-v`；这是资料对应变换，没有再次镜像制作模型。

这 867 个对应顶点只使用肩部连接组 71 和长飘带组 58、59、60、61、62。证据见 `Reference/NativeRibbonMapping.json`，保存逐顶点位置记录、UV、实际权重、源文件校验值和 PMX 骨骼相关性。参考显示的五组分布不是骨骼父子表，也不证明第三方权重与未编辑游戏原件逐字节相同。PMX 的 25 节 MMD 链不可直接当作游戏组编号。

## 运行时接口参考

SilentNightSound 官方 GI-Model-Importer v7.0 的 playing-mods 发行包含 `653c63ba4a73ca8b-vs_replace.txt`。其原始反汇编明确从 `vs-t0` 读取 float4 骨骼行，每组 3 行，位置使用仿射变换，法线和切线使用前三列。当前本机 GIMI 的 `Core/GIMI/main.ini` 仍将该 shader hash 标为 filter `12345564`。

资料出处与校验值见 `Reference/NativeSkinningLayout.json`。这建立了具体接口依据，但没有观察当前游戏 TPS 绘制；v0.7 仅在上述 filter 匹配且原生骨骼视图存在时启用，否则沿用 v0.6.2 绑定。

作者页面：https://gamebanana.com/mods/536070

官方发行：https://github.com/SilentNightSound/GI-Model-Importer/releases/tag/v7.0

## v0.7 的实际改动

主 agent 使用独立 Blender MCP 9877，保存 `LumineTPSMitaobin_RibbonBraid.blend`。其他 agent 的 9876 工程未操作。原生参考也已作为隐藏参考加入原 `RibbonBraid_Staging.blend`。

12,036 个后辫顶点改用实际飘带权重剖面，上部 2,210 个根部顶点固定头组 7，并在辫身起点平滑过渡。发带采样对应发面，刚性金属发饰按完整零件跟随挂点；花饰仍在头部固定范围。

游戏端以五个虚拟组驱动每侧辫身：负 X 侧 118–122，正 X 侧 123–127。计算使用 `H * Q * inverse(A) * C * inverse(Q)`：H 为头组 7，A 为原肩部连接 71，C 为飘带 58–62；Q 将参考飘带静止空间变换到辫子空间，右侧 Q 包含反射。由此扣除原肩部运动、保留飘带相对摆动，再挂到头部；右侧反射在运行时发生。

保持原位置、法线、切线、全部索引、UV 和 DDS；没有再次抬裙。新增 BraidBlend 保存 16,130 条变化的导出绑定记录，旧 BodyBlend 留作兼容回退。只有原 BodyBlend 规则增加调用，其余头脸与材质规则保留原文。原生 0–117 组逐行复制，新增处理只作用于发辫使用的虚拟组。计算前后恢复 VS 骨骼视图及占用的 CS 资源槽。

## 验证与剩余范围

五组静止/旋转测试含不同头部、肩部变换，头部局部镜像误差小于 2e-7。HLSL 经 Windows D3DCompiler 编译为 cs_5_0，无编译诊断；在独立 D3D11 WARP 软件设备执行相同五组数据，并测试退化肩部矩阵回退，最大结果误差约 2.39e-7。详见 `RibbonBraidValidation.json`。

这些测试没有使用游戏矩阵，也没有确认实际游戏绘制进入兼容分支。若重载后行为仍完全等同旧版，需继续核对实际接口；不能据编译成功认定已注入。未新增人体/头发碰撞求解器，原飘带碰撞是为原衣服设计的，重定位后不能保证辫子不穿身。最终仍由用户跑动、转头、转身观察确认，无需以截图或抓帧作为前提。

GIMI hunting、verbose_overlay、show_warnings 均保持 0。原 `DISABLED_LumineTPS` 保持停用。
