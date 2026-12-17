# #MEDIA32 构建来源再核实：在机 system_a 与现有构建树不一致

- 时间：2026-12-16（会话 OpenCode-1216-A）
- 只读证据：
  1. 机内 `system_a` 前 324449 个 4096 字节块（1,328,943,104 bytes）SHA256 = `9523823499aef5ada4ca084294a2984e904ae7a66321f289e1b0fe5b28fac3d0`。
  2. 该哈希与 `D:/capture/TB371FC-20261210-A17-RC9/system.raw` 完全一致（RC9 `system.img` sparse SHA256 `c12a1eeb...`），且机内 EROFS superblock：magic e0f5e1e2，blkszbits 12，root_nid 72，inos 4409，blocks 324449，build_time 1796893165。
  3. 当前 WSL AOSP 构建树 `out/target/product/tb371fc/system.img`：Dec12 构建，339557 blocks，SHA256 `4219c44d...`；与在机 system_a 不一致。
  4. 用 `fsck.erofs --extract` 解出 RC9 system.raw 后与构建树 `out/.../system/` 做 `rsync -rcn --delete` 校验：共 7375 行差异（大量 `usr/`、`xbin/` 等删除/差异），说明现有构建树的 system 产物与在机 RC9 不是同一内容基线。
  5. 当前 `boot_a` 已是 #04 候选 `boot-qmp01.img`（回读哈希一致，USB/无线 ADB/键盘正常）。
- 结论：若直接用现有构建树重建 `systemimg` 并刷 system_a，将不只改变 `mediaserver`，还会带入 Dec10→Dec12 的 7375 项系统内容差异，不能算 #MEDIA32 单变量验证。需先解决基线一致问题或改用针对 RC9 的精确更新方案。尚未改源码/构建/刷入。
