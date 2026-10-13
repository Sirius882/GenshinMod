# 莫娜去帽 MCP 实操

2026-10-13 已通过 Blender MCP 完成旧教程的模型编辑、LightMap 修正、XXMI 导出、工程保存、打包和本机部署。

成品 Mod 交付目录：`E:\GIMI\Mods\MonaNoHat`。可编辑工程、预览、Mod ZIP、源素材和检查报告位于 [Models/MonaNoHat](../Models/MonaNoHat/README.md)。过程脚本与日志仅保存在 `.cache/mona-nohat/`。

去除帽体与帽前饰章，共删除 1,012 个三角形。头发、发饰和身体保留。最终导出 12,983 个顶点；身体 BUF 内容与未修改样例逐字节一致。LightMap 只编辑头发的阴影通道，保留其他通道和未修改压缩块；使用 BC7 Linear 和 11 级 mipmap。实际操作和验证细节见成品 README、Validation.json 与 ModManifest.json。

初次制作仅验证了离线导出与部署。后续用户已在游戏内检查，两套服装帽子均仍存在；当前交付未通过游戏验收。正在核对资源哈希与绘制匹配，详见 [莫娜去帽加载诊断](莫娜去帽加载诊断.md)。