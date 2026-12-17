# #08 主动扫描防回归、熄屏断连与后台找回 · 离线证据核对

- 时间：2026-12-16（OpenCode-1216-A，接班号 117）
- 类型：纯离线证据/源码核对；**未操作设备、未扫描/断开/重连、未诱导固件崩溃、未改 Wi-Fi 配置或内核**。
- 证据：`D:/capture/TB371FC-20261215-P0/WiFi-NLO01-Gemini.md`、`WiFi-Recovery01-Gemini.md`、`PNO01-Gemini-20261216.md`、`WiFi-NLO01/`、`WiFi-Recovery01/`、`Night-1216-0237/Recheck/PNO/`（`pno01-A-off/B1/B2/B3/B4`、`wifi-screenoff-8602.txt`、`overlay/facts.txt`、`overlay/res/values/config.xml`）、`USB3/Link01/`（`Antutu01/`、`wireless.log` 等）、仓库 `aosp17/device/lenovo/tb371fc/wifi/README.md`；V3.8 #08 条目及补充。

## 1. 四子项事实与未验边界

| 子项 | 已有事实/通过范围 | 仍缺的决定性证据/反例 |
|---|---|---|
| 08a 主动扫描防回归 | `e880e6fcd` 在 ath11k 接收 beacon/probe response 时补真实 `CLOCK_BOOTTIME`；WiFi01 10 轮有效主动扫描目标 10/10 可见且有 IPv4；610 样本带时间，316 条早于本轮样本被过滤。修前有目标 AP TSF < 本机 uptime 的反例。 | 修后尚未拿到同一“AP TSF < 本机 uptime”反例条件复测；按 V3.8 未回归不重做、不改机主 AP、不放宽过滤；若再漏网才按同次 scan completion 对齐内核 BSS/native/framework/单调时钟。 |
| 08b 首次失联来源 | 历史 AnTuTu 亮屏压测中无线先丢，ADB 无线末样本 1758.69 s，本地去认证 1928.867 s，固件 RDDM 1937.597 s，FW_INIT_DONE 1947.902 s，PMF QoS 返回 -108 在 1957.349 s；首次失联早于固件崩溃记录；有线仍能取到同 system_server/SurfaceFlinger PID、uptime 匹配。 | 缺首次失联前同轮 AP/网关/端侧日志、DRIVER 去认证原因、beacon loss/省电/固件状态与主机 ARP/ND/收发时间线；不能用“无线 ADB 断”单独断言 Wi-Fi 已断；不把老网络 5745MHz/149、本地 reason 4、PNO -3 混成一次故障；需自然复现的只读取证，禁止故意诱发崩溃。 |
| 08c 恢复/异常重载 | WR01 生命周期清理候选针对恢复期 pdev stats -110、MHI_CB_EE_RDDM、WMI 超时、peer/STA 与 PMF QoS -108，带出 REGISTERED/cleanup 相关修复；正常路径已有 PCI 重绑 cooling 5→4→5、亮屏 90/90 ACK、接线熄屏 45/45 记录；普通开关未恢复时单次原生 PCI 重新探测可恢复关联/IPv4/HTTP 200、有线与 TLS 同启动（禁止自动重绑）。`WiFi-Recovery01/recovery.patch` 仅隔离重编 core.o，device-gate 119 模块 6832 导入零冲突；`WiFi-NLO01/nlo.patch` 不采用，47 个导出 CRC 变化导致 ABI 门禁失败，不能刷新 symvers 绕过。 | 仍未实证异常固件重载后的恢复，缺同轮重启工作线程、注销、`reconfigure_complete`、WMI/HTC credit、旧会话/对象所有权与热管理读取阻塞栈；缺真实 RDDM 下锁生命周期与恢复时间线；不得自动重绑或故意制造崩溃。当前不把正常重绑通过外推为异常恢复已修。 |
| 08d 后台 PNO/自动找回 | 历史 SS03+UG01 wiphy 有 16 个扫描 SSID/16 组匹配及 WoWLAN net detect，但无运行时 START_SCHED_SCAN 命令表、ath11k 缺 sched_scan_start/stop 与结果回调，NLO 路径 ABI 未过；`wifi-screenoff-8602.txt`、`pno01-A-off.txt` 在无软件 PNO 时是 `PNO_REQUEST -> PNO -3/not supported`。PNO01 Vendor RRO 声明 `config_wifiSwPnoEnabled=true`；实验机在 wifi 命名空间设置 `software_pno_enabled=true` 后读回 `mSoftwarePnoEnabled=true`，四轮（含一次重启）都出现 `SW_PNO_START -> CONNECTED`（约 1.399–1.420 s）并取得 IPv4，第三、四轮 HTTPS HEAD 200。 | 未验全新安装/清除实验设置后的默认值（RRO 仅一项开关，实际 DeviceConfig 默认可能仍为 false）；未验不接电脑/真实拔线深睡失联后的原生自动找回 3 轮；未验完整 PNO 命中/WoWLAN 唤醒/关联/DHCP/DNS/HTTPS 全链路、功耗与长时间待机；未验 firmware 结果事件/休眠衔接；不新增轮询、保活或强制开关，不能以接线熄屏设置项冒充默认自动找回。 |

## 2. 当前裁定与离线可推进边界

- **08a**：历史主动扫描修复与 10/10 验证保留，缺少“修后同反例条件”是现场/AP 时机依赖；不重做、不改时钟/过滤策略。
- **08b/08c**：首次失联来源和异常 RDDM 恢复都不能离线定因；WR01 候选/隔离 recovery.patch 仅作记录，未提交或刷入；等待自然异常现场及安全条件采同轮日志，禁止自动重绑或诱导崩溃。PNO01/WiFi02 旧候选不得在 KB01+PNO01 上直接回刷或与 LPM01 混测。
- **08d**：PNO01 + 实验设置已有四轮接线熄屏自连与部分 HTTPS 证据，但离“新装默认/真实深睡拔线 3 轮自动找回”仍有差距；当前不改 RRO、不启用周期保活、不改 framework。
- 本轮无可独立实施的附加代码/配置修改，也没有将旧 WiFi02/nlo 候选启用；#08 继续保持待现场/条件，保留已有成果。

## 3. 下一轮最小现场/条件实验（需用户允许，不自动触发）

1. **08a 回归（仅在自然出现 AP 时钟落后条件时）**：同次有效扫描完成对齐内核 BSS、native、framework、目标 AP TSF/本机 uptime；报告目标可见、IPv4，不硬编码 SSID/信道。
2. **08b/08c 自然异常窗口**：开启低开销只读主机与端侧时间线（wlan 状态/驱动日志/固件事件、网关 ARP/ND、省电），不主动诱发崩溃；若自然出现 RDDM，保存同轮重启/重载/恢复 API 与 PMF 首错，停止后续自动动作并保留现场。
3. **08d 真实自动找回**：完成全新安装默认值确认，在不接电脑/真实深睡失联条件下做 3 轮自动找回，记录 SW_PNO_START、唤醒、关联、DHCP、DNS、HTTPS 与功耗；不与 #01 大文件、带坞、LPM 候选混测，不播放声音、不自动解锁。
- 本报告归档 `D:/capture/TB371FC-20261216-OpenCode/08-wifi/wifi-offline-audit.md`，已同步 hub；未操作设备、未修改代码/候选。
