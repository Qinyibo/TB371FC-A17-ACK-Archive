# TB371FC · StockELF01

本地 8761c4d591f36f33c28a63d0a985e21f4991f789。证据在 D:/capture/TB371FC-20261215-P0/StockELF01/。只处理机主允许的现有原厂指纹与安全依赖，无新增闭源件，不含刷写授权。
- 实机页大小 4096，Android 产品最大页大小 16384，全局 ELF 检查继续启用。196 个目标内 170 个满足 16 KiB 或更高；保留 17 个 SSC 和 9 个无法直接摘除的 QSEE/Goodix 单独例外。路径与 SHA-256 见 approved-4k.tsv。libgf_ca、libgf_hal、fingerprint.default.so 不豁免。
- 真机 QSEE 监听器就绪、AIDL 指纹和 Gatekeeper 注册。12 项原厂输入经 AOSP ELF 检查器核对 SONAME、依赖与符号。正式树以独立模块名及原生 install_symlink 解决原厂入口名与真实 SONAME 不同的问题。BP 语法和本地目录模型已过，新 Soong 整图和产物尚未验。
- 291 条规则，零阻断，45 待审。现机组合 SS03 + UG01 119 模块匹配、6832 项导入无冲突，683 项标签无 unlabeled。WiFi02 单独检查 685 项无 unlabeled，仍未刷。
- 自检使用原仓库 pins 和实机 ELF 路径哈希集合，删除历史配置多开的三个例外。内核页大小由最终配置确认，加载清单以所选源码和交付文件双向核对。错页大小、旧报告、换件、新路径、遗漏及错用 101 项基线均拒绝。未改安全凭据、系统服务、分区和已有两份策略改动。
