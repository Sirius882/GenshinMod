# Blender MCP 工具链

2026-10-13 已在本机安装并实际验证。Blender 操作优先通过 MCP 完成；所有 Blender 操作仍由主 agent 执行。

## 本机安装

| 组件 | 版本或位置 |
| --- | --- |
| Blender | 5.2.2 LTS，`C:\Program Files\Blender Foundation\Blender 5.2\blender.exe` |
| MCP 服务端 | `mcp-for-blender==2.1.9`，MCP SDK 1.30.0 |
| Python 环境 | `F:\GenshinMod\tools\BlenderMCP\.venv`，Python 3.12.10 |
| Blender 插件 | `C:\Users\qhd\AppData\Roaming\Blender Foundation\Blender\5.2\scripts\addons\blender_mcp.py` |
| 插件源码备份 | `tools/BlenderMCP/addon/blender_mcp.py`，来自 2.1.9 发布包 |
| Codex MCP 名称 | `blender`，注册在 `C:\Users\qhd\.codex\config.toml` |
| 连接地址 | `127.0.0.1:9876`，已核对实际监听地址 |
| 现有模型插件 | XXMI Tools 1.8.2，仍保存为启用状态 |

插件 SHA-256：`eb0facf69781a30e69792532087d8d41c6a14fcd323353250abe7988ee297fa5`。

Codex 使用 `tools/BlenderMCP/.venv/Scripts/python.exe` 启动 `tools/BlenderMCP/server_bootstrap.py`，通过标准 MCP stdio 协议访问 Blender。插件在 Blender 启动后自动开启连接。服务端与插件的遥测均已关闭。

`tools/BlenderMCP/requirements-lock.txt` 记录实际安装的全部依赖；`release.json` 记录发布包来源和 SHA-256。长期使用的源码、脚本与虚拟环境保存在 `tools/`，临时文件全部位于 `.cache/blender-mcp/`。启动脚本会重建所需缓存目录，并设置临时目录、Python 字节码缓存和服务端数据目录，删除缓存不会删除安装。

## 使用

先启动 Blender：

```powershell
& 'F:\GenshinMod\tools\BlenderMCP\Start-Blender.ps1'
```

脚本启动带界面的 Blender 进程供 MCP 使用，无需操作图形界面。检测到已有 Blender 进程时不会再启动实例；如果该进程没有提供 MCP，请在 Blender 的侧栏 **MCP for Blender** 中开启连接，或在保存工作后重新启动 Blender。只保留一个监听 9876 的 Blender 实例。

本次已安装并保存插件启用状态，并实测自动连接。2026-10-13 后续会话已提供原生 `blender` MCP 工具；重新启动 Blender 后，`get_addon_status` 确认协议 13 匹配、遥测关闭，`execute_blender_code` 确认 XXMITools 启用。优先使用原生工具；也可使用已验证的标准 MCP 客户端入口：

```powershell
$python = 'F:\GenshinMod\tools\BlenderMCP\.venv\Scripts\python.exe'
$client = 'F:\GenshinMod\tools\BlenderMCP\call_tool.py'
& $python $client get_scene_info
& $python $client list
```

有参数的调用：将 JSON 参数写入 `.cache/blender-mcp/` 中的文件，再将文件的绝对路径作为第三个参数。例如 `execute_blender_code` 的参数为 `{"code":"import bpy\nprint(bpy.app.version_string)"}`；`look` 的参数可用 `{"mode":"angles","target":["对象名"],"views":["front","three_quarter"],"max_size":1000}`。

客户端将文本结果打印到标准输出，将最近结果写入 `.cache/blender-mcp/last-result.json`；返回的图片也写入同一缓存目录。参数解析、MCP 错误和 Blender 执行错误都会使客户端返回失败。

优先使用这些工具：

- `get_addon_status`：检查插件协议、连接与遥测状态。
- `get_scene_info`：读取对象、材质、修改器、网格与权重信息。
- `execute_blender_code`：在 Blender 主线程执行 Python，可调用 `bpy` 和 XXMI Tools 操作符。
- `look`：获取当前视口或多个观察角度的图片，隐藏窗口时也能通过离屏渲染生成图片。

已枚举到 9 个 MCP 工具。其余工具包括外部素材搜索、导入和生成，本次未配置外部服务或验证这些功能。

## 验证结果

本次实际使用 MCP SDK 建立 stdio 会话，完成初始化、工具枚举及 10 次工具调用：

1. 检查插件协议兼容性、遥测关闭状态和场景读取。
2. 在专用测试场景创建立方体，修改位置，设置材质节点、倒角修改器，并断言顶点数与 UV 层存在。
3. 读取修改结果，通过 `look` 获得两个观察角度的图片，人工检查图片内容正常。
4. 通过 `execute_blender_code` 调用 XXMI Tools 导入 `.cache/toolchain/Mona/` 样例并导出到 `.cache/blender-mcp/MonaMod/`。
5. 导出 13,855 个顶点、2 个 IB、3 个 BUF、5 个 DDS 及 `Mona.ini`。检查所有 INI 引用存在、文件非空、缓冲区大小与 stride 相符，索引未越界。
6. 保存 `.blend` 后通过 MCP 重新打开，再读取场景并检查 MCP 插件与 XXMI Tools 仍然启用。

保存后的可复用 `call_tool.py get_scene_info` 再次成功；`pip check` 返回无依赖问题。部分文本调用耗时约 0.02–0.06 秒，XXMI 导入导出约 1.75 秒；首次材质截图含初始化耗时约 7.74 秒，莫娜截图约 0.16 秒。这些是本次调用的实测时间，不能当作所有模型的耗时保证。

验证证据位于 `.cache/blender-mcp/`：

- `installation.json`、`verification.json`：安装与 MCP 验证结果。
- `verification-client.log`、`verification-server.log`：标准 MCP 调用日志。
- `mcp-viewport-4.png`：带材质和倒角的测试立方体。
- `mcp-viewport-6.png`：莫娜模型的正面和斜视图。
- `XXMI-validation.blend`、`blender-verification.json`、`MonaMod/`：XXMI 保存与导出验证。

莫娜截图用于确认几何和视口反馈，未设置角色材质节点来还原游戏中的纹理显示。未验证游戏注入、当前版本哈希适配或游戏内效果。测试样例与验证证据属于缓存，删除 `.cache/` 后不会保留。

## 来源

- 上游项目：https://github.com/ahujasid/blender-mcp
- 发布包：https://pypi.org/project/mcp-for-blender/2.1.9/
- Codex MCP 文档：https://developers.openai.com/codex/mcp/

## 2026-10-13 去帽示例验收

主 agent 使用 Blender MCP 完成 Mona/MonaCN 索引分析与生成；当前仅索引版本部署到 `E:\GIMI\Mods\MonaNoHat` 后，用户游戏观察确认帽子已正确去除、头发阴影未处理，并认可示例任务完成。此前离线验证与完整缓冲区包失败记录仍按原范围保留，不能混同。

操作与交付见 [莫娜去帽 MCP 实操](莫娜去帽MCP实操.md)，排错方法见 [Mod 加载避坑经验](Mod加载避坑经验.md)。
