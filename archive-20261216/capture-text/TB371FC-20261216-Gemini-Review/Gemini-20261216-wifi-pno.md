### A. 构建期默认机制核对：结论与反例

**结论：不存在。** 在不改 Wifi 主线模块/框架代码、不加开机脚本或守护进程的前提下，AOSP 没有受支持的构建期机制能让 `wifi/software_pno_enabled` 新装默认 `true`。

**源码依据与机制排查：**

1. **硬编码缺省值**：`DeviceConfigFacade.java:424-425` 调用 `DeviceConfig.getBoolean("wifi", "software_pno_enabled", false)`，走的是旧版 `Settings.Config` 接口，键不存在时直接返回调用点硬编码的 `false`。
2. **`SettingsProvider` 无 `config` 构建期预设**：`SettingsProvider.java`（及 `SettingsState.java`）中，`res/values/defaults.xml` 仅初始化 `system`/`secure`/`global` 三张表；`SETTINGS_TYPE_CONFIG`（`settings_config.xml`）仅从 `/data/system/users/0/` 持久化读写，不加载任何只读分区默认配置。
3. **四类疑似机制核对（均不能提供 `wifi` namespace 默认值）**：
* **`aconfig_flags.pb`**：仅服务于 aconfig 生成的 `Flags.*()` 及 `aconfigd`，**不会回灌**给旧版 `DeviceConfig.getBoolean()` 查询路径。
* **`trusted_defaults` / `device_config_overrides**`：`RESET_MODE_TRUSTED_DEFAULTS` 是回退到“受信任配置下发包曾写入的值”，并非读取只读分区预设文件；`override` 也是运行时写入 `userdata` 的覆盖层。
* **`UpdatableDeviceConfigService`（ConfigInfrastructure 模块）**：仅将 `DeviceConfigService` 主线化，底层仍落盘到 `SettingsProvider` 的 `config` 表，AOSP 原生无只读分区 seed 加载逻辑。
* **RRO Overlay**：只能覆盖 `ServiceWifiResources` 的 `config_wifiSwPnoEnabled`，无法写入 `DeviceConfig`。


4. **唯一“原生”反例**：线上设备通过 **GMS Phenotype / 云端配置下发**动态写入 `DeviceConfig`；但这属于联网后云端策略，非构建期落盘，纯 AOSP 环境不存在。

---

### B. 你的结论是否成立 & 覆盖/清除风险

**结论：完全成立。** `a479a7c74` 仅固化了 RRO 侧（`WifiGlobals.isSwPnoEnabled()`）；全新刷机或清空 `userdata` 后，`settings_config.xml` 无该键，`DeviceConfigFacade` 回落 `false`，`WifiScanningServiceImpl` 仍会拒绝进入 `SwPnoScanState`。

**除恢复出厂/清数据/`device_config delete` 外，还会覆盖或清除该值的情况：**

1. **RescueParty / PackageWatchdog 回滚**：系统连续异常重启触发 `RescueParty`（`LEVEL_RESET_SETTINGS_UNTRUSTED_DEFAULTS`）时，会调用 `DeviceConfig.resetToDefaults()`，清除 `root`/shell（非受信任包）写入的条目。你日志中已出现 `bootstrap-apexd-failed` 异常重启，若触发阈值该值会被直接抹掉。
2. **GMS Phenotype 同步覆盖**：若设备安装 GMS，云端下发 `wifi` namespace 配置（`DeviceConfig.setProperties()`）会覆盖本地手工 `put` 的值（除非测试模式下禁用了同步）。
3. **命令复位**：任何 `device_config reset untrusted_defaults wifi` 或 `trusted_defaults` 操作。

---

### C. 边界内唯一正当路径、缺失证据与可推翻判据

**结论**：在“原生化、零脚本、不改上游 framework/Wifi 模块”的边界内，**无法固化，应明确记为“依赖上游/暂不能固化”**。

* **唯一正当路径（必须突破边界）**：上游（或本地自编 Wifi APEX）修改 `packages/modules/Wifi` 中 `DeviceConfigFacade.java` 将 `software_pno_enabled` 默认值改为 `true`，或推动上游取消该 DeviceConfig 门控、改为 RRO 单控 / 迁移至可构建期覆盖的 aconfig flag。
* **缺失证据**：尚未核对在机实际运行的 Wifi APEX（`service-wifi.jar`）与 `/mnt/aosp17/aosp17-qpr2-work` 源码是否版本一致，无法 100% 排除在机 DEX 内部默认值已被上游改动。
* **可被下一次观测推翻的判据**：
1. 执行 `device_config delete wifi software_pno_enabled`（或清空 `userdata`）后重启，在不手工 `put` 的前提下，若 `dumpsys wifi` 仍显示 `mSoftwarePnoEnabled = true` 且熄屏日志出现 `SW_PNO_START`，则本审计结论被推翻（说明在机 APEX 默认值已为 `true` 或存在未知预设源）。
2. 反之，若重启后变回 `false` 且日志报 `PNO is not available`，则彻底证实当前方案未固化。