# MavuikaLily 火烧头发隐藏排查经验

记录 `MavuikaLily`（玛薇卡 · 莉莉 0.1.1）在元素战技状态下隐藏原版火烧头发特效时的最终方案、排查路径与可复用经验。

## 最终生效方案

在 [MavuikaLily.ini](file:///F:/GenshinMod/work/MavuikaLily/Mod/MavuikaLily.ini)（由 [package.py](file:///F:/GenshinMod/work/MavuikaLily/scripts/package.py) 生成、 [check_package.py](file:///F:/GenshinMod/work/MavuikaLily/scripts/check_package.py) 校验，repo 与 `E:\GIMI\Mods\MavuikaLily\` 全部 33/33 文件 SHA-256 一致，`MavuikaLily.ini` SHA-256：`5112b8a1c0231596982d0eef877c4a779f90976db02f8541176be77ee34a3209`）中保留/新增以下 `handling = skip`：

| 节名 | 哈希 | 类型 | 作用与证据 |
| --- | --- | --- | --- |
| `TextureOverrideLilyHelmetOff` | `8f86c652` | IB | 隐藏头盔（沿用旧规则） |
| `TextureOverrideLilyHairOff` | `f6c93dd3` | IB | 隐藏常规主发（沿用旧规则） |
| `TextureOverrideLilyHair2Off` | `5bee95b2` | IB | 隐藏旧版 5.3 `Hair2`（保留兼容） |
| `TextureOverrideLilyHair2V54Off` | `59eb991a` | IB | 隐藏 5.4+ `Hair2`（头顶/面前火发；`FrameAnalysis 000370` 实测 `diff 369->370 = 0 px`） |
| `TextureOverrideLilyHairFlameOff` | `b7d843db` | IB | 隐藏技能背后长火发几何绘制（`FrameAnalysis 000369`：`IndexCount:20352`、`byte_width=40704`、`vb0=8cf2d26d`、`yellow_px: 33 → 13980`） |
| `TextureOverrideLilyHairFlameTexOff` | `8b904bb1` | Texture（`ps-t3`） | **关键修复**：临时按键开关单独跳过 `8b904bb1` 即隐藏可见火发，`3256c9cd` 无影响 |

同时移除了此前基于错误假设添加的 `[ShaderOverrideLilyHairFlameVS]`（`hash = fb28c8b623a7f571`）。

> 已知边界：`8b904bb1` 是全局贴图哈希 `handling = skip`（未限定特定 VS/PS/IB）。本次在正常模式（`启用调试` OFF、`导出着色器` OFF、`日志` 禁用）下已通过用户实机验收；若后续版本或特定特效出现误伤，可再针对 `8b904bb1` 的具体调用点收窄匹配条件。

## 关键现象与排查过程

1. **旧版哈希漂移**  
   玛薇卡原包中的 `Hair2` IB 为 `5bee95b2`，实抓 5.4+ 已变为 `59eb991a`（`vb0=b467ca3e`，`15930` 个 R16 索引）。补充 `59eb991a` 后，头顶/面前火焰隐藏，但背后长火发仍在。
2. **仅跳过 `b7d843db` 仍显示火发**  
   `FrameAnalysis-2026-12-25-193628`（在 `000373` 卡死截断）抓到 `000369`（`ib=b7d843db`，`vs=fb28c8b623a7f571`，`ps=82d45a9fdf65a036`，`ps-t2=3256c9cd`，`ps-t3=8b904bb1`），像素对比显示它确实绘制了黄色火发区域（`19,025` px 变化，`yellow_px: 33 → 13980`）。但加入 `b7d843db` 后，实机仍看到火烧头发。
3. **排除了 `hunting = 0` vs `2` 的假相关**  
   早期几轮测试恰好出现「开调试隐藏、关调试显示」，曾怀疑 release 模式（`hunting = 0`）下 `EnableTextureOverrides` 没触发。通过配对调试日志与本机 `E:\GIMI\d3d11.dll`（`1.4.6.0`）反汇编证伪：
   - `run1`（`hunting=0`、`log_level=debug`）：`DrawIndexed(IndexCount:20352)` 命中 `286` 次，`LilyHairFlameOff] handling = skip` 命中 `373` 次，`No active draw call to skip = 0`，画面**仍显示**；
   - `run2`（`hunting=2`、`log_level=debug`）：`DrawIndexed(IndexCount:20352)` 命中 `353` 次，`LilyHairFlameOff] handling = skip` 命中 `471` 次（`= 118 + 353`），全进程仅 **1 个** `FrameAnalysisContext`（`ExecuteCommandList = 0`），画面**仍显示**；
   - 反汇编确认：`ParseHunting`（`0x18013c756`）在 `hunting == 0` 时会强制设为 `2`；`RunCommandList`（`0x18009117b`）直接保存 `&call_info` 指针；`handling = skip`（`0x1800983d1`）写入 `call_info.skip`（`[rbp+0x43]`）；`FrameAnalysisContext::DrawIndexed`（`0x1800f94f7`）在调用原 `DrawIndexed` 前检查该字节。
4. **用临时按键 INI 热重载二分定位**  
   不再反复写 4–5 GB 日志，改为在 `E:\GIMI\Mods\` 临时放入独立 `TempFlameDiag.ini`（测完即删），配合 `F10` 热重载逐项开关：
   - 第 1 轮：分别跳过 `b7d843db` 出现的 3 个 VS（`fb28c8b623a7f571`、`6d1a54a398546819`、`41fa03789ac953a1`）、3 个 PS（`82d45a9fdf65a036`、`6ad07ada50c1b7ea`、`f3b47c7ce605e82c`）均无效；同时跳过两张火焰贴图（`3256c9cd`、`8b904bb1`）时按一下消失、再按一下出现；
   - 第 2 轮：拆分两张贴图后，`F7`（仅 `3256c9cd`）无影响，`F9`（仅 `8b904bb1`）单独即可开关隐藏。

## 可复用避坑经验

- **抓帧不完整且「IB 已 skip 但画面仍在」时，优先用二分按键定位**：在 `E:\GIMI\Mods\` 放一个临时独立 `namespace` 的 `Temp*.ini`，用 `F10` 热重载依次隔离 VS、PS、单张贴图，比反复重启写多 GB 日志快得多；注意避开常用全局键（`F6` 为 `$costume_mods`、`F8` 为帧抓取、`F10` 为重载、`F12` 为提示）以及已有角色模组占用的数字键。
- **不要把偶发的相关现象直接写成代码注释或结论**：遇到「开/关调试表现不同」时，先做单变量配对对照（同 Mod、仅改一个参数）并核查实际日志/反汇编，避免引入无效 hook（如本次移除的 `ShaderOverrideLilyHairFlameVS`）。
- **检查悬空符号链接导致的「无日志」假象**：本次 `E:\GIMI\d3d11_log.txt` 原先是指向已删除路径 `F:\GenshinMod\.cache\mona-nohat-diagnosis\d3d11_log.txt` 的失效符号链接；`_wfsopen` 失败时 DLL 会静默把 `log_level` 重置为 `0`。遇到「开了 debug 却没有日志输出」，先检查目标文件属性。
- **XXMI 启动器行为**：
  - 每次启动会按启动器设置重写 `E:\GIMI\d3dx.ini`（覆盖手动修改的 `hunting` 等字段），排查阶段改开关应通过启动器 UI；
  - 使用 `unlockfps_nc.exe` 时，XXMI 启动日志里的 `Failed to verify d3d11.dll -> YuanShen.exe hook!` 可能是误报，应以 `com_log1.txt` / `d3d11_log.txt` 为准。
- **大日志分析与清理**：`log_level = debug` 运行 1 分钟左右即可产生 4–5 GB 日志。分析时优先用 Python 16 MB 分块字节扫描（`bytes.find` / `count`）而非逐行字符串 `.lower()`；排查完毕务必恢复 `d3dx.ini` 与启动器日志设置，并清理临时诊断 INI、大日志和帧抓取目录。
