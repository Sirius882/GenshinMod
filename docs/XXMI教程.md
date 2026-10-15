# XXMI 原神 Mod 工具链

本项目现在以 XXMI Launcher 管理的 GIMI、XXMI Tools 和 gui_collect 为开发主线。XXMI 仍建立在 3DMigoto 技术上；旧教程的缓冲区、INI、权重和纹理知识仍可参考，但安装入口、插件和加载路径以本文为准。
本文档正文为AI生成，不保证准确正确。遇到问题时可根据末尾附链接查询原始信息。

## 本机工具与路径

以下为 2026-10-12 的安装记录，不代表以后仍是最新版本。

| 工具 | 版本 | 本机位置 |
| --- | --- | --- |
| XXMI Launcher | 2.4.6，复用已有安装 | `C:\Users\qhd\AppData\Roaming\XXMI Launcher\Resources\Bin\XXMI Launcher.exe` |
| XXMI DLL / GIMI | 1.2.2 / 8.9.1，已有部署 | `E:\GIMI`，Mod 目录为 `E:\GIMI\Mods` |
| Blender | 5.2.2 LTS | 见 [Blender 说明](Blender说明.md) |
| XXMI Tools | 1.8.2，已安装并启用 | 安装包 `tools/XXMI/XXMITools_v1.8.2.zip` |
| gui_collect | 1.3.0 | `tools/XXMI/gui_collect/launch.bat` |
| Python | 3.12.10，复用已有安装 | `C:\Users\qhd\AppData\Local\Programs\Python\Python312\python.exe` |
| Paint.NET | 5.1.12，便携版 | `tools/Paint.NET/PaintDotNet.exe` |
| DirectXTex | 2026.5.8.1 | `tools/DirectXTex/texconv.exe`、`texdiag.exe` |

当前原神游戏程序为 `F:\miHoYo Launcher\games\Genshin Impact Game\YuanShen.exe`。开发时通过 XXMI Launcher 的 GIMI 启动游戏，Mod 放入 `E:\GIMI\Mods`。2026-10-12 的初始安装验证没有启动游戏或部署测试 Mod；2026-10-13 的去帽示例已完成部署并获用户游戏验收，见文末补充。

XXMI Launcher 负责更新加载器及 GIMI 包；Blender 插件由 XXMI Tools 自己的发行包更新。不要将根目录旧开发包中的 DLL 覆盖到 `E:\GIMI`，也不要同时启用旧版 GIMI Blender 插件。

`tools/` 保存可复用工具，已加入 Git 忽略规则；临时脚本、过程日志、转换结果和验证样例放在 `.cache/`。用户允许需要长期留存的运行日志、原生 FrameAnalysis 数据保留在运行目录；成品和可复用工具不放缓存。

## 抓取与整理模型

1. XXMI Launcher 设置中打开 GIMI 的 **Enable Hunting**。本机已设置 `enable_hunting = true`，并将 `E:\GIMI\d3dx.ini` 的 `hunting` 改为 `2`，允许进入 Hunting 模式而不默认开启画面覆盖。
2. 通过 XXMI Launcher 启动游戏，关闭影响目标模型的 Mod。官方教程提供 `F6` 开关，但也说明个别 Mod 可能不受此开关控制。
3. 按小键盘 `0` 切换 Hunting；按 `Ctrl+F12` 查看当前加载器的 Hunting 按键说明，按该说明定位目标 IB 哈希。
4. Hunting 模式下按 `F8` 抓取帧。将生成的 FrameAnalysis 目录交给 gui_collect，输入目标 IB 哈希并执行提取。
5. 保留提取出的 `hash.json`、VB/IB 和纹理。后续 Blender 导出需要原始目录和其中的哈希信息。

在 PowerShell 中从项目根目录启动 gui_collect，可使用：

```powershell
$taskCache = 'F:\GenshinMod\.cache\toolchain'
New-Item -ItemType Directory -Path $taskCache -Force | Out-Null
$env:TEMP = $taskCache
$env:TMP = $taskCache
$env:PYTHONPYCACHEPREFIX = "$taskCache\pycache"
Push-Location 'F:\GenshinMod\tools\XXMI\gui_collect'
try { .\launch.bat } finally { Pop-Location }
```

gui_collect 自身的配置属于持久设置，可保留在其工具目录。实际帧抓取与提取操作需在游戏运行时完成，本次只验证了 gui_collect 应用初始化。

## Blender 导入与导出

1. 在 Blender 的 **File > Import** 选择 **XXMI dump folder**，导入 gui_collect 整理后的目录。旧格式也可使用 **3DMigoto Frame Analysis Dump** 导入对应 VB/IB 文本。
2. 编辑模型时保留需要的顶点组、UV 和模型自定义属性；不要任意改动数字顶点组名称。
3. 在 3D 视图按 `N` 打开侧栏，选择 **XXMI Tools**。设置 **Dump** 为含 `hash.json` 的原始提取目录，设置 **Output** 为另一个输出目录，游戏选择 **Genshin Impact**。
4. 点击 **Export Mod**，确认生成 INI、缓冲区、索引和纹理。输出目录不能与原始提取目录相同。
5. 将完成的 Mod 文件夹放入 `E:\GIMI\Mods`，游戏中按 `F10` 重新加载配置。测试时使用与当前游戏版本一致的哈希与提取资源。

## 纹理编辑

Paint.NET 已能直接打开 DDS；本机保存配置界面显示内置 `DdsFileTypePlus v1.12.14.0`，无需再安装旧教程链接的 DDS 插件。另存 DDS 时需要主动选择正确编码，本次看到默认值为 BC1，不能直接当作 BC7 使用。Diffuse 通常使用 BC7 sRGB；LightMap 等数据纹理应保留其原始格式和色彩空间，不能一律套用 sRGB。需要继续编辑的图层可另存 PDN。

DirectXTex 可用于检查格式或在 PNG 和 DDS 间转换。以下仅为 Diffuse 示例，输出到临时目录；Mip 数量应按目标纹理需求设置。

```powershell
& .\tools\DirectXTex\texdiag.exe info '目标纹理.dds'
& .\tools\DirectXTex\texconv.exe -ft png -o '.cache\toolchain\texture-test' '目标纹理.dds'
& .\tools\DirectXTex\texconv.exe -f BC7_UNORM_SRGB -m 1 -o '.cache\toolchain\texture-test' '修改后纹理.png'
```

## 初始离线验证（2026-10-12）

- Blender 5.2.2 重启后仍能加载已启用的 XXMI Tools 1.8.2。
- 使用官方资产仓库的莫娜样例导入 Head 和 Body；每个对象保留 107 个顶点组、1 个 UV 层及自定义法线。
- 实际启动 Blender 图形界面，显示模型和 XXMI Tools 面板，并点击 **Export Mod** 成功导出。
- 导出包含 13,855 个顶点、2 个 IB、3 个 BUF、5 个 DDS 及 `Mona.ini`；INI 引用的资源存在，缓冲区大小与 stride 相符，索引未越界。
- gui_collect 1.3.0 应用初始化成功；Paint.NET 实际打开 1024×1024 的 BC7 DDS；DirectXTex 完成 DDS → PNG → BC7 sRGB DDS 转换。

验证日志、样例和截图位于 `.cache/toolchain/`，包括 `blender-verification.json`、`blender-xxmi-gui.png` 和 `paint-dds-gui.png`，可随缓存清理。Blender 已按用户要求关闭。

未验证当前游戏中的注入、实际帧提取和显示效果。莫娜样例属于旧资源；验证通过只能证明本次模型处理流程可运行，不能保证旧哈希适用于当前游戏。

## 教程来源

本地优先阅读本页，再按需要参考 `Guides/XXMI/` 中下载的维护者说明：

- [XXMI Launcher README](../Guides/XXMI/XXMI-Launcher-README.md)
- [XXMI Tools README](../Guides/XXMI/XXMITools-README.md)
- [建模工作流](../Guides/XXMI/modding-101.md)
- [XXMI Tools 操作](../Guides/XXMI/xxmi_tools.md)
- [Hunting 与抓取](../Guides/XXMI/hunting.md)
- [纹理基础](../Guides/XXMI/textures-101.md)

这些页面于 2026-10-12 下载，部分图片与链接仍依赖上游网站。根目录 `Guides/CN_*.md` 为早期 GIMI 教程，作为基础知识和旧项目参考。

官方来源：

- https://github.com/SpectrumQT/XXMI-Launcher
- https://github.com/leotorrez/XXMITools/releases/tag/v1.8.2
- https://leotorrez.github.io/modding/
- https://github.com/Petrascyll/gui_collect/releases/tag/v1.3.0
- https://github.com/paintdotnet/release/releases/tag/v5.1.12
- https://github.com/microsoft/DirectXTex/releases/tag/may2026
- 验证模型：https://github.com/SilentNightSound/GI-Model-Importer-Assets/tree/main/PlayerCharacterData/Mona

## 2026-10-13 游戏验收补充

当前去帽示例通过主 agent 的 Blender MCP 分析导出，并部署到 `E:\GIMI\Mods\MonaNoHat`。用户进入游戏确认帽子正确去除、头发阴影未处理，接受这个范围并要求收工。成功的是保留原生顶点/蒙皮、仅临时替换头部 IB 的版本；旧完整缓冲区包已停用保留。

旧教程哈希、日志创建匹配和离线检查不能单独证明游戏绘制成功；本次也未查明旧包失败的唯一根因。详细做法见 [莫娜去帽 MCP 实操](莫娜去帽MCP实操.md) 与 [Mod 加载避坑经验](Mod加载避坑经验.md)。

## 通用教程资料

Gamebanana 的原神教程目录作为通用排错、贴图、绑定与导出的补充来源；逐篇阅读覆盖和当前工具适用边界见 [原神通用教程阅读记录](原神通用教程阅读记录.md)。特定游戏版本适配的旧哈希不直接套用到当前包。
