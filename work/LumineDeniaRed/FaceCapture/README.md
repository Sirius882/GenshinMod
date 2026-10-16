# 普通荧原版脸部读取

2026-10-16。读取已完成：`FrameAnalysis-2026-10-16-123447` 和 `123510` 各包含眉毛、嘴部/下脸、眼部三个原生动态网格，共 2,042 顶点。已恢复临时 Hunting、Launcher 开关并移除交付目录中的辅助 INI。后续候选口型见 [FaceAnimation/README.md](../FaceAnimation/README.md)；以下保留可复用读取说明。

成品边界：仅使用当前 GIMI 已支持的 TextureOverride、资源复制、CustomShader 和标准 INI/BUF/IB/DDS/HLSL。不得修改游戏文件、游戏内存或 GIMI DLL，不新增注入器、加载器补丁或运行时外部依赖。Hunting/FrameAnalysis 是制作阶段的内置读取功能，采集后恢复设置；成品运行不依赖 Hunting、Python 或采集工具。

游戏只可短时间运行，因此先离线配置，再由用户完成两次单帧采集。无须截图、手动找哈希或全场景导出。

1. 游戏和 XXMI Launcher 关闭时运行 `Configure.py`，使用项目已有 Python。配置将 GIMI Hunting 改为 2、Launcher 的 GIMI Hunting 开关打开、默认导出改为 mono，并启用 dump_usage。此前设置仅保存到项目 `.cache`，不会保存 Launcher 凭据副本。
2. 用 XXMI 启动游戏，进入普通荧的角色界面，先保持闭嘴静止。按一次小键盘 `0` 打开 Hunting，再按一次 `F8`；等待卡顿结束。
3. 播放一段荧会开口的语音，在张嘴时再按一次 `F8`。等待结束后即可关游戏，无须留在游戏中等分析。
4. 原生资料由 3DMigoto 保存到 `E:\GIMI\FrameAnalysis-*`。这属于项目明确豁免的原生采集资料；后续分析和临时文件仍放项目 `.cache`。
5. 运行 `Configure.py --restore`，恢复本工具改过的设置并移除交付目录中的读取辅助 INI。若这些设置被其他人更改，脚本停止，避免覆盖新设置。

辅助规则在脸贴图 `cdabcf6f` 的优先级 -3 读取原始绑定，早于当前 -2 保存、Texture++ -1 替换及 2 恢复/隐藏。它不改变资源、索引、顶点或绘制状态。全局只记录日志；网格/常量读取只在原生脸匹配时启用，另外保留隐藏前的原始 VB/IB、VS 输入和脸贴图。读取辅助单独放在 `E:\GIMI\Mods\LumineDeniaRedCapture`，不覆盖已验收候选。

需要分别核对中性与开口样本中的网格数量、stride、原始顶点顺序及坐标变化。拿到数据前，不能宣称已经读到原版表情或方案 2 已实现。公开的 TravelerGirl 身体参考包没有独立脸部 VB/IB；当前脸部哈希表的普通荧 Mouth/Brows 项也为空，不能套用其他角色数据。
