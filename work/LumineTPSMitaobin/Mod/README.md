LumineTPS → mitaobin v0.4，2026-10-14。
头脸屏蔽规则改用运行日志确认的活动脸贴图哈希 a0bde18c，保留原资源 ref 保存/恢复顺序。
裙摆使用腿部皮肤三角面重心权重，并对贴入腿体的顶点做法线方向留缝；原版运行时裙布物理仍未提取。
原第三方 TPS 继续 DISABLED；v0.3 保留在 DISABLED_LumineTPSMitaobin_v0_3。
独立 Blender 工程 LumineTPSMitaobin_HeadFace.blend 使用 MCP9877，未操作其他 agent 的 MCP9876。
请 F10 重载后观察头脸和裙腿；重点检查待机、走跑、抬腿、转身。详见 HeadFaceValidation.json。
