# [[TB371FC-M3-REPORT]] A17 社区基座进度表 · 2026-12-13

当前在统一构建的离线验收后段，同步进行 VINTF 实例核对与原生实现核验。按以下验收点打分，每项 2 分，暂估 46/100。维度划分与权重为本轮工程判断。以各项证据为准，不用该分数推算工时、日用稳定度或放行刷机。

| 维度 | 本轮计分 | 已有证据 | 未计分项 |
|---|---:|---|---|
| 统一构建 | 7/10 | 锁定源码输入、配置校验、同树内核、外部模块重建、装机挑选与去重、两种组合 ABI 核对、两次镜像打包一致 | 独立目录无旧路径依赖、脱离历史镜像生成 boot 与 vendor、候选实机冷启回归 |
| VINTF | 2/10 | 实机兼容性复现、未覆盖清单与注册表逐项关联 | 旧声明实机退出、活跃私有服务分类处理、标准 HIDL 迁移、原生设备清单生成、去旧兼容矩阵注入、策略版本自然匹配、checkvintf 成功、实机 VTS |
| Vendor 原生化 | 5/10 | 物理 vendor 去叠挂、AIDL Boot Control、Lights、USB 与 Thermal、Power | Wi-Fi 纯产品链回归、图形与 memtrack、音频传感器及健康链、剩余旧服务退役、全量依赖与镜像从产品构建 |
| 设备基本功能 | 7/10 | UFS 启动、持久数据、显示与背光、触控、联网记录、音频基本收放、硬解记录 | 影像与指纹、供电与休眠、外设综合。最大音量失真和设置页 144 Hz 仍待跟踪，不计入稳定通过 |
| 稳定与安全 | 1/5 | 已有同次长时间运行样本 | 消除服务重启与新增崩溃、循环压力、低功耗热稳定性、enforcing 冷启复测 |
| 社区交付 | 1/5 | 部分依赖提取清单及哈希验证 | 三仓锁定依赖、可分发性审核、第二环境全冷编、独立安装升级回退验收 |

## 本轮变化

- 19fa5ba9b。C208 外置模块编译头文件路径进入 genksyms，锁定路径拼写，加入过渡组合和同名提供方完整导出校验。旧 release04 负例命中闪光灯 9 处。新组合 101+12，6445 导入。新 boot 加旧 vendor 为 101+18，6718 导入。均无版本冲突。1902 项导出仍有 59 个不同，限 Venus 和 I2C HID。不得外推任意混用。
- release05 与 release06 打包清单逐字节相同。候选路径 /var/tmp/tb371fc-power-1212a/unified-1213/exports-1213/release05/。boot/boot.img 40525824 B，SHA-256 58f5f9df3c1f60c34f3640c7d8504c53164e28269866b0f6702ead84dfc8a978。vendor/vendor.img 561504256 B，SHA-256 304f3b915fe94b71b0f77366d25e709c13dd7b597dfc4b85901abcfc838c31a9。0 unlabeled。见 SHA256SUMS.05/06、neg04.log、comb05.log、both05.log、export05.txt 和 pack05/06.log。
- c258d1aa9。实机 svcs01/02 两次 check01.tsv 和 check02.tsv 相同。48 项中 HIDL 26 项在跑，17 项未观察到，AIDL 5 项未观察到。标准硬件包 AIDL 18 类，HIDL 7 类，media.c2 重叠。独立元数据副本去旧 supplicant 片段仅去掉 1 个不匹配，其余 55 文件内容无变化。wifi02.tsv 与 wifi02.log 仍为 47 项与 SELinux 30.0，不兼容，退出码 65。未改运行系统。不得删正在服务的 HIDL 或改大版本绕过。
- 下一步针对策略和旧产品注入查清来源。memtrack 需用真实 MSM 统计，SurfaceFlinger 同一个 drm-client-id 3 重复出现在多个 fd，禁止直接累加。memtrack.kona.so 所需 KGSL 路径缺失，AOSP 示范实现只返回虚拟 GPU。
- 设备保留 Venus01 + C208，A 槽，boot_completed=1，运行至约 20000 s，system_server 918，Permissive，vendor.camera-provider-2-4 仍在 restarting。本轮只读，无刷写、无重启、未改音量。未 push。

本地提交 c258d1aa9fd865e6535c62f339994c22d69d27d3
