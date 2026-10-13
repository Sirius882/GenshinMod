# MonaNoHat：莫娜去帽成品

制作日期：2026-10-13。按 `Guides/CN_MonaWalkthrough.md` 的去帽教程实操，使用本机 Blender MCP、Blender 5.2.2 LTS 和 XXMI Tools 1.8.2 完成模型编辑和导出，使用 DirectXTex 完成 DDS 编码。

**后续验收状态（2026-10-13）：用户在游戏内确认两套服装的帽子均仍存在。当前包的离线检查通过，但游戏效果未通过，不能视为当前游戏版本可用成品。** 排查见 [加载诊断](../../docs/莫娜去帽加载诊断.md)。

## 成品与工程

- 本机 Mod 交付目录：`E:\GIMI\Mods\MonaNoHat`。
- `Mod/`：可安装的 Mod，包含 `Mona.ini`、2 个 IB、3 个 BUF、5 个 DDS。
- `MonaNoHat-Mod.zip`：同一 Mod 的分发包，解压后得到 `MonaNoHat/`。
- `MonaNoHat.blend`：仅包含本次编辑场景的 Blender 工程，纹理已打包，含 107 个数字顶点组、原始 UV 和自定义法线。
- `Source/Mona/`：导出所需的源模型与 hash.json；包含修正后的 LightMap，因此重新导出也会带上修正。
- `Source/OriginalTextures/MonaHeadLightMap.dds`：未修改的原始 LightMap。
- `Textures/`：可编辑 PNG、头发阴影修正蒙版及 Blender 预览纹理。
- `BeforeAfter.png`、`Preview.png`、`HeadPreview.png`：通过 MCP 取得的 Blender 预览。
- `Validation.json`、`ModManifest.json`：交付检查结果与 Mod 文件 SHA-256。

## 本次完成的教程步骤

1. 通过 MCP 导入官方仓库中的莫娜旧样例，保留原始文件。该样例在本机既有工具链验证中已保存。
2. 分析网格连通部分，并通过 MCP 创建分离预览以识别帽体与帽前饰章。
3. 只删除这两个组件：858 个导入网格顶点、1,012 个三角形。保留双马尾、蝴蝶结、头部其他装饰和身体。
4. 保留 107 个骨骼顶点组、UV、模型自定义属性和自定义法线。
5. 修正头发 UV 覆盖区域中的 LightMap G 通道，将帽檐遮蔽部分提高到 128。修改源 PNG 时保持 R/B/A 通道及蒙版以外像素完全不变，没有全图反转 alpha。
6. 将 LightMap 编码为 `BC7_UNORM`（Linear），生成 11 级 mipmap；未修改区域的原始顶层 BC7 压缩块逐字节保留，修改区域仍有 BC7 有损压缩误差。
7. 通过 XXMI Tools 导出 12,983 个顶点。头部包含 4,136 个导出顶点、4,884 个三角形；身体包含 8,847 个导出顶点、11,938 个三角形。
8. 验证所有 INI 资源引用、BUF 大小、stride、索引范围及原始 draw 匹配条件。身体三份缓冲区内容与未修改样例逐字节一致，身体索引仅改变必要的头部顶点偏移。
9. 保存 `.blend`，重新打开后通过 MCP 检查场景、对象、纹理、UV、顶点组和法线，并再次成功导出。
10. 打包并复制 Mod 到本机交付目录，逐文件核对 SHA-256。部署核对结果记录在 `Validation.json`。

模型本身带有原始 VB 中未被当前 Head/Body 索引引用的顶点。保留它们以避免改动导出法线与切线；XXMI 导出只使用被面引用的顶点。可编辑工程使用本机实际路径；如果迁移工程目录，请在 XXMI 面板重新设置 Dump 和 Output。

## 后续排查候选

已准备 [IndexOnlyCandidate](IndexOnlyCandidate/README.md)，分别覆盖 Mona 和 MonaCN 的头部索引，保留原生顶点与蒙皮。两套各有 1012 个帽子三角形被退化、非帽索引字节不变。此候选已于 2026-10-13 部署到 `E:\GIMI\Mods\MonaNoHat`，原包保留在 `E:\GIMI\Mods\DISABLED_MonaNoHat_FullBuffer` 并停用，等待游戏验证，暂不含头发 LightMap 修正；不能与原完整缓冲区 Mod 同时启用。它减少资源匹配依赖，但仍要求当前游戏顶点编号与绘制范围和源素材一致。

## 游戏加载

使用 XXMI Launcher 的 GIMI 启动原神，分别检查莫娜两套服装，并避免同时启用其他替换同一模型的 Mod。在游戏中按 `F10` 重新加载 INI。

原完整缓冲区包已完成离线处理与部署，但用户游戏验收失败；当前交付改为上述仅索引候选，尚待用户重新验收。Blender 预览采用普通材质，不等同于游戏着色器。此素材和 hash.json 属于旧样例，是否适配当前游戏版本、服装和面部绘制仍需游戏内确认；若没有效果，需要用当前游戏抓取更新哈希和资源，不能据本次离线检查宣布当前版本兼容。