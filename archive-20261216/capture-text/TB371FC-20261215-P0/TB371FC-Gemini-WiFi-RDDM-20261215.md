# 请交叉审查 TB371FC 亮屏 Wi-Fi 断流及 QCA6390 固件恢复失败

你是熟悉 Linux ath11k、mac80211 和 AOSP NetworkStack 的内核工程师。请读完下面的同一次真机证据、源码与离线候选 diff。只做交叉分析，不操作设备。请先给最能区分根因的一次实验，再给候选改动的审查结论。引用官方代码、邮件原文或可核对的提交，区分确定事实、推断和缺证。不要泛列 Wi-Fi 优化清单。

## 请回答这四个问题

1. **首次断流发生在哪里？** 无线 ADB 先失联，之后 IPv4 与 IPv6 邻居先后不可达，最后才有本地断开和 RDDM。如何区分 QCA6390 TX/RX 环停滞、AP 没回应、802.11 省电交互以及 IP 配置本身出错？给唯一优先实验。要求列出采样点、时钟、正常对照、反例、恢复原状的方法。特别说明要观察哪些 ARP、NS/NA、DHCP 和驱动收发完成事件，如何防止观测流量改变省电行为。
2. **固件断言如何解释？** 只有截断的 whal_umac_tcl_srng_suspe，能否对应到同硬件同固件的已知问题？本地断开后才看到 RDDM，可能是拆连接时暴露较早故障。请给依据和证伪办法。不要补全截断字符串或直接推定整机进入了休眠。
3. **恢复为什么约 10 秒后失败？** 请核对下方锁顺序。mac_op_start 持 conf_mutex 等 reconfigure_complete；同时热管理读 cur_state 需要该锁。如果恢复线程在移除 cooling_device 时等待一个活跃 sysfs 读取退出，是否会形成有上限的互等？还有哪些执行路径能造成同样的 PMF QOS -108？请给最少可区分的 trace 点和判据。不要仅凭时间相近认定锁冲突。
4. **复核最小补丁。** 末尾为已离线编译的 6.18.65 改动。检查对象所有权、首次探测失败、恢复失败、正常卸载和温控状态重放。是否真的需要额外修改 wait 超时处理或 WMI 发包时序？没有独立证据时不要混入。若有更直接的上游修复，请给提交哈希或邮件版本、适用条件与必要前置。

回答限一页主结论。给首因和恢复失败各一个最强假设、一个反证，再给最小实验和能否合入的意见。禁止关闭 NUD、改 framework 容错、定时切 Wi-Fi、自动解绑重绑、盲加延时、延长超时、关闭温控、硬编码信道或替换成 qcacld。不故意让固件崩溃，不改路由器，不提供涉及个人数据的采集方案。

## 现场与反例

- Lenovo TB371FC，SM8250-AC，AOSP 17 QPR2，ACK 6.18.65，SS03 boot + UG01 vendor，QCA6390 hw2.0 PCIe，ath11k_pci + mac80211 + AOSP AIDL Wi-Fi + nl80211。固件 0x10121492，2021-11-04 11:23。亮屏，未接 USB，安兔兔 12.0.4 测试中。当前内核 Wi-Fi 模块 Build ID 见后文。
- 无线 ADB 最后成功样本 uptime 1758.69 秒，wlan0 up。后来无线连接超时，机主仍见画面在动。1879.237 秒安兔兔到结果页。接回 USB 后仍为同次启动、同一 system_server 与应用进程。没有抓到第一包丢失，失联不能直接当作断开关联。
- Android Wi-Fi 历史第一次关键邻居失败为 IPv4，目标等于恢复后 IPv4 默认网关。第一次重新获取配置成功时仅见 IPv6 默认路由。第二次关键邻居失败为 IPv6，目标匹配当时 IPv6 默认路由。随后配置超时，Android 明确进入 CMD_IP_CONFIGURATION_LOST。RSSI 在两次关键失败附近分别约 -34、-35 dBm。速率字段是框架统计，不足以确认双向数据在正常传送。
- 时间轴请分别看。NeighborEvent 的 @ 数字是毫秒，内核方括号为秒，Android 日期时间为设备自身日志。用事件配对和时间差核对，不用 PC 墙钟硬对齐。不要把 IPv4、IPv6 的两次失败压缩为一次。
- 同一开机普通开关 Wi-Fi 一次仍认证超时。只在 Wi-Fi 已关且确认唯一网卡后，一次手动 PCI 驱动重新探测，打开 Wi-Fi 后自动关联回 5745 MHz。IPv4、Android VALIDATED、HTTP HEAD 两次 200、无线 ADB 恢复。ICMP 0/2。安兔兔保留原进程并显示成绩。现场恢复不等于永久修复。未采到路由器侧日志或故障时包级记录。

## 一、Android 网络栈与框架原始摘录

只隐藏网络标识和地址。family 和 default_gateway_families 为本机脚本按地址与默认路由逐项比对的附注。

```text
03:00:45.094117 - [IpReachabilityMonitor] WARN ALERT neighbor went from: NeighborEvent{@1834204,RTM_NEWNEIGH,if=2,IPv4,NUD_PROBE,[MAC]} to: NeighborEvent{@1844188,RTM_NEWNEIGH,if=2,IPv4,NUD_FAILED,[null]}
   family=4 same_as_default_in_reprovisioned_routes=False same_as_current_default=True
03:00:45.095426 - INVOKE onReachabilityFailure(FAILURE: LOST_PROVISIONING, NeighborEvent{@1844188,RTM_NEWNEIGH,if=2,IPv4,NUD_FAILED,[null]}, NUD event type: NUD_ORGANIC_FAILED_CRITICAL, loss reason: reachability_loss_organic)
   family=4 same_as_default_in_reprovisioned_routes=False same_as_current_default=True
03:00:54.294656 success default_gateway_families=[6]
03:01:08.645751 - [IpReachabilityMonitor] WARN ALERT neighbor went from: NeighborEvent{@1857756,RTM_NEWNEIGH,if=2,IPv6,NUD_PROBE,[MAC]} to: NeighborEvent{@1867740,RTM_NEWNEIGH,if=2,IPv6,NUD_FAILED,[null]}
   family=6 same_as_default_in_reprovisioned_routes=True same_as_current_default=True
03:01:10.953976 - [IpReachabilityMonitor] WARN ALERT neighbor went from: NeighborEvent{@1867740,RTM_NEWNEIGH,if=2,IPv6,NUD_FAILED,[null]} to: NeighborEvent{@1870048,RTM_NEWNEIGH,if=2,IPv6,NUD_FAILED,[null]}
   family=6 same_as_default_in_reprovisioned_routes=True same_as_current_default=True
03:01:13.253908 - [IpReachabilityMonitor] WARN ALERT neighbor went from: NeighborEvent{@1870048,RTM_NEWNEIGH,if=2,IPv6,NUD_FAILED,[null]} to: NeighborEvent{@1872348,RTM_NEWNEIGH,if=2,IPv6,NUD_FAILED,[null]}
   family=6 same_as_default_in_reprovisioned_routes=True same_as_current_default=True
03:01:51.653860 - [IpReachabilityMonitor] WARN ALERT neighbor went from: NeighborEvent{@1900764,RTM_NEWNEIGH,if=2,IPv6,NUD_PROBE,[MAC]} to: NeighborEvent{@1910748,RTM_NEWNEIGH,if=2,IPv6,NUD_FAILED,[null]}
   family=6 same_as_default_in_reprovisioned_routes=True same_as_current_default=True
03:01:51.655201 - INVOKE onReachabilityFailure(FAILURE: LOST_PROVISIONING, NeighborEvent{@1910748,RTM_NEWNEIGH,if=2,IPv6,NUD_FAILED,[null]}, NUD event type: NUD_ORGANIC_FAILED_CRITICAL, loss reason: reachability_loss_organic)
   family=6 same_as_default_in_reprovisioned_routes=True same_as_current_default=True
03:02:09.752052 - ERROR Provisioning failed (DC_PROVISIONING_TIMEOUT): wrong network configuration. DHCPv4 failed and no usable IPv6 obtained before provisioning timeout expired
03:02:09.753131 failure default_gateway_families=[]
```

```text
 03:02:38.526 processed=DefaultState org=EnabledState dest=<null> what=CMD_RECOVERY_DISABLE_WIFI
 03:00:44.805 processed=L2ConnectedState org=L3ConnectedState dest=<null> what=CMD_RSSI_POLL rssi=-34 tx=5.9, rx=2.4
 03:00:45.178 processed=L2ConnectedState org=L3ConnectedState dest=WaitBeforeL3ProvisioningState what=CMD_IP_REACHABILITY_FAILURE
 03:00:54.296 processed=L2ConnectedState org=L3ProvisioningState dest=L3ConnectedState what=CMD_IP_CONFIGURATION_SUCCESSFUL
 03:01:51.000 processed=L2ConnectedState org=L3ConnectedState dest=<null> what=CMD_RSSI_POLL rssi=-35 tx=3.2, rx=0.0
 03:01:51.730 processed=L2ConnectedState org=L3ConnectedState dest=WaitBeforeL3ProvisioningState what=CMD_IP_REACHABILITY_FAILURE
 03:02:12.554 processed=L2ConnectedState org=L3ProvisioningState dest=DisconnectedState what=CMD_IP_CONFIGURATION_LOST
 03:02:13.394 processed=ConnectableState org=DisconnectedState dest=<null> what=NETWORK_DISCONNECTION_EVENT
```

## 二、内核错误与恢复原始摘录

```text
[ 1928.867360] wlan0: deauthenticating from AP by local choice (Reason: 3=DEAUTH_LEAVING)
[ 1934.724971] ath11k_pci 0000:01:00.0: failed to request fw stats: -110
[ 1934.725013] ath11k_pci 0000:01:00.0: failed to request fw pdev stats: -110
[ 1937.596698] ath11k_pci 0000:01:00.0: firmware crashed: MHI_CB_EE_RDDM
[ 1937.728793] ath11k_pci 0000:01:00.0: wmi command 20488 timeout
[ 1940.964823] ath11k_pci 0000:01:00.0: wmi command 20488 timeout
[ 1944.036818] ath11k_pci 0000:01:00.0: wmi command 20488 timeout
[ 1947.108842] ath11k_pci 0000:01:00.0: wmi command 24577 timeout
[ 1947.108887] ath11k_pci 0000:01:00.0: failed to submit WMI_PEER_CREATE cmd
[ 1947.125065] wlan0: failed to insert STA entry for the AP (error -11)
[ 1947.450004] mhi mhi0: Requested to power ON
[ 1947.450026] mhi mhi0: Power on setup success
[ 1947.772958] mhi mhi0: Wait for device to enter SBL or Mission mode
[ 1947.882790] ath11k_pci 0000:01:00.0: fw_version 0x10121492 fw_build_timestamp 2021-11-04 11:23 fw_build_id 
[ 1947.902006] ath11k_pci 0000:01:00.0: Last interrupt received for each CE:
[ 1957.348926] ath11k_pci 0000:01:00.0: failed to send WMI_PDEV_SET_PARAM cmd
[ 1957.348956] ath11k_pci 0000:01:00.0: failed to enable PMF QOS: (-108
[ 1957.349006] Hardware became unavailable during restart.
[ 1957.349224] WARNING: CPU: 3 PID: 6841 at net/mac80211/util.c:1900 ieee80211_reconfig+0x3a0/0x18f8 [mac80211]
[ 1957.401222] WARNING: CPU: 3 PID: 6841 at net/mac80211/driver-ops.c:41 drv_stop+0x88/0x18c [mac80211]
[ 1957.535994] ath11k_pci 0000:01:00.0: failed to process regulatory info -22
```

```text
Asserted in whal_umac_recipe_patched.c:whal_umac_tcl_srng_suspe
[ 2149.832825] wlan0: authentication with AP timed out
[ 2210.142445] ath11k_pci 0000:01:00.0: qca6390 hw2.0
[ 2210.720820] ath11k_pci 0000:01:00.0: fw_version 0x10121492 fw_build_timestamp 2021-11-04 11:23 fw_build_id 
[ 2218.942784] wlan0: authenticated
[ 2218.977651] wlan0: associated
```

1947.902 到 1957.349 间隔约 9.447 秒。前者对应 FW_INIT_DONE 分支中的环统计输出，后者是 PMF 命令失败。没有直接记录等待开始时刻和返回值。下列是网络恢复后单独抓到的 Thermal HAL 读取，确认实际调用和周期，不能回推故障时该任务必然在等待。

```text
3622.15 24137.26
570
 android.hardwar-570     [002] d....  3623.592097: readstate: (ath11k_thermal_get_cur_throttle_state+0x0/0x54 [ath11k])
 android.hardwar-570     [002] d....  3625.591475: readstate: (ath11k_thermal_get_cur_throttle_state+0x0/0x54 [ath11k])
 android.hardwar-570     [002] d....  3627.591497: readstate: (ath11k_thermal_get_cur_throttle_state+0x0/0x54 [ath11k])
3627.60 24179.53
```

## 三、本机原始源码关键段

内核相对路径基于 drivers/net/wireless/ath/ath11k/。每段保留原始行号范围，省略处用空行隔开。

**AOSP packages/modules/Wifi/service/java/com/android/server/wifi/ClientModeImpl.java**

```java
// L4481–4496
    private void handleIpConfigurationLost() {
        mWifiInfo.setInetAddress(null);
        mWifiInfo.setMeteredHint(false);

        mWifiConfigManager.updateNetworkSelectionStatus(mLastNetworkId,
                WifiConfiguration.NetworkSelectionStatus.DISABLED_DHCP_FAILURE);

        /* DHCP times out after about 30 seconds, we do a
         * disconnect through supplicant, we will let autojoin retry connecting to the network
         */
        mFrameworkDisconnectReasonOverride = WifiStatsLog.WIFI_DISCONNECT_REPORTED__FAILURE_CODE__DISCONNECT_IP_PROVISIONING_FAILURE;
        mWifiMetrics.logStaEvent(mInterfaceName, StaEvent.TYPE_FRAMEWORK_DISCONNECT,
                StaEvent.DISCONNECT_IP_CONFIGURATION_LOST);
        mWifiNative.disconnect(mInterfaceName);
        updateCurrentConnectionInfo();
    }

// L4576–4588
            mNudFailureCounter = new Pair<>(curTime, 1);
        }
        if (mNudFailureCounter.second >= mWifiGlobals.getRepeatedNudFailuresThreshold()) {
            // Disable and disconnect due to repeated NUD failures within limited time window.
            mWifiConfigManager.updateNetworkSelectionStatus(config.networkId,
                    WifiConfiguration.NetworkSelectionStatus.DISABLED_REPEATED_NUD_FAILURES);
            handleIpReachabilityLost(lossReason);
            mNudFailureCounter = new Pair<>(0L, 0);
            return;
        }

        retriggerL3Provisioning(config);
    }

// L7243–7249
                case CMD_IP_CONFIGURATION_LOST: {
                    if (!isFromCurrentIpClientCallbacks(message)) break;
                    // Get Link layer stats so that we get fresh tx packet counters.
                    getWifiLinkLayerStats();
                    handleIpConfigurationLost();
                    reportConnectionAttemptEnd(
                            WifiMetrics.ConnectionEvent.FAILURE_DHCP,
```

**启动方 mac.c**

```c
// L6292–6311
static void ath11k_mac_wait_reconfigure(struct ath11k_base *ab)
{
	int recovery_start_count;

	if (!ab->is_reset)
		return;

	recovery_start_count = atomic_inc_return(&ab->recovery_start_count);
	ath11k_dbg(ab, ATH11K_DBG_MAC, "recovery start count %d\n", recovery_start_count);

	if (recovery_start_count == ab->num_radios) {
		complete(&ab->recovery_start);
		ath11k_dbg(ab, ATH11K_DBG_MAC, "recovery started success\n");
	}

	ath11k_dbg(ab, ATH11K_DBG_MAC, "waiting reconfigure...\n");

	wait_for_completion_timeout(&ab->reconfigure_complete,
				    ATH11K_RECONFIGURE_TIMEOUT_HZ);
}

// L6325–6351
	ath11k_mac_drain_tx(ar);
	mutex_lock(&ar->conf_mutex);

	switch (ar->state) {
	case ATH11K_STATE_OFF:
		ar->state = ATH11K_STATE_ON;
		break;
	case ATH11K_STATE_RESTARTING:
		ar->state = ATH11K_STATE_RESTARTED;
		ath11k_mac_wait_reconfigure(ab);
		break;
	case ATH11K_STATE_RESTARTED:
	case ATH11K_STATE_WEDGED:
	case ATH11K_STATE_ON:
	case ATH11K_STATE_FTM:
		WARN_ON(1);
		ret = -EINVAL;
		goto err;
	}

	ret = ath11k_wmi_pdev_set_param(ar, WMI_PDEV_PARAM_PMF_QOS,
					1, pdev->pdev_id);

	if (ret) {
		ath11k_err(ar->ab, "failed to enable PMF QOS: (%d\n", ret);
		goto err;
	}
```

**等待上限 core.h**

```c
// L70–71
#define ATH11K_RECONFIGURE_TIMEOUT_HZ (10 * HZ)
#define ATH11K_RECOVER_START_TIMEOUT_HZ (20 * HZ)
```

**恢复方 core.c**

```c
// L2298–2327
static int ath11k_core_reconfigure_on_crash(struct ath11k_base *ab)
{
	int ret;

	mutex_lock(&ab->core_lock);
	ath11k_hif_irq_disable(ab);
	ath11k_hif_ce_irq_disable(ab);
	ath11k_thermal_unregister(ab);
	ath11k_dp_pdev_free(ab);
	ath11k_spectral_deinit(ab);
	ath11k_ce_cleanup_pipes(ab);
	ath11k_wmi_detach(ab);
	ath11k_dp_pdev_reo_cleanup(ab);
	mutex_unlock(&ab->core_lock);

	ath11k_dp_free(ab);
	ath11k_hal_srng_clear(ab);

	ab->free_vdev_map = (1LL << (ab->num_radios * TARGET_NUM_VDEVS(ab))) - 1;

	clear_bit(ATH11K_FLAG_CRASH_FLUSH, &ab->dev_flags);

	ret = ath11k_core_qmi_firmware_ready(ab);
	if (ret)
		goto err_hal_srng_deinit;

	clear_bit(ATH11K_FLAG_RECOVERY, &ab->dev_flags);

	return 0;


// L2480–2498
static void ath11k_core_restart(struct work_struct *work)
{
	struct ath11k_base *ab = container_of(work, struct ath11k_base, restart_work);
	int ret;

	ret = ath11k_core_reconfigure_on_crash(ab);
	if (ret) {
		ath11k_err(ab, "failed to reconfigure driver on crash recovery\n");
		return;
	}

	if (ab->is_reset)
		complete_all(&ab->reconfigure_complete);

	if (!ab->is_reset)
		ath11k_core_post_reconfigure_recovery(ab);

	complete(&ab->restart_completed);
}

// L2549–2567
	ab->is_reset = true;
	atomic_set(&ab->recovery_count, 0);
	reinit_completion(&ab->recovery_start);
	atomic_set(&ab->recovery_start_count, 0);

	ath11k_coredump_collect(ab);
	ath11k_core_pre_reconfigure_recovery(ab);

	reinit_completion(&ab->reconfigure_complete);
	ath11k_core_post_reconfigure_recovery(ab);

	ath11k_dbg(ab, ATH11K_DBG_BOOT, "waiting recovery start...\n");

	time_left = wait_for_completion_timeout(&ab->recovery_start,
						ATH11K_RECOVER_START_TIMEOUT_HZ);

	ath11k_hif_power_down(ab, false);
	ath11k_hif_power_up(ab);
```

**QMI 的两个关键分支 qmi.c**

```c
// L3234–3241
		case ATH11K_QMI_EVENT_SERVER_EXIT:
			set_bit(ATH11K_FLAG_CRASH_FLUSH, &ab->dev_flags);
			set_bit(ATH11K_FLAG_RECOVERY, &ab->dev_flags);

			if (!ab->is_reset)
				ath11k_core_pre_reconfigure_recovery(ab);
			break;
		case ATH11K_QMI_EVENT_REQUEST_MEM:

// L3261–3268
		case ATH11K_QMI_EVENT_FW_INIT_DONE:
			clear_bit(ATH11K_FLAG_QMI_FAIL, &ab->dev_flags);
			if (test_bit(ATH11K_FLAG_REGISTERED, &ab->dev_flags)) {
				if (ab->is_reset)
					ath11k_hal_dump_srng_stats(ab);
				queue_work(ab->workqueue, &ab->restart_work);
				break;
			}
```

**发送失败转换 wmi.c**

```c
// L314–336

	if (ab->hw_params.credit_flow) {
		wait_event_timeout(wmi_ab->tx_credits_wq, ({
			ret = ath11k_wmi_cmd_send_nowait(wmi, skb, cmd_id);

			if (ret && test_bit(ATH11K_FLAG_CRASH_FLUSH,
					    &wmi_ab->ab->dev_flags))
				ret = -ESHUTDOWN;

			(ret != -EAGAIN);
			}), WMI_SEND_TIMEOUT_HZ);
	} else {
		wait_event_timeout(wmi->tx_ce_desc_wq, ({
			ret = ath11k_wmi_cmd_send_nowait(wmi, skb, cmd_id);

			if (ret && test_bit(ATH11K_FLAG_CRASH_FLUSH,
					    &wmi_ab->ab->dev_flags))
				ret = -ESHUTDOWN;

			(ret != -ENOBUFS);
			}), WMI_SEND_TIMEOUT_HZ);
	}
```

**CE 拒绝发送 ce.c**

```c
// L741–746
			ath11k_ce_poll_send_completed(ab, pipe->pipe_num);
	}

	if (test_bit(ATH11K_FLAG_CRASH_FLUSH, &ab->dev_flags))
		return -ESHUTDOWN;
```

**温控设备读、注册与卸载 thermal.c**

```c
// L25–35
ath11k_thermal_get_cur_throttle_state(struct thermal_cooling_device *cdev,
				      unsigned long *state)
{
	struct ath11k *ar = cdev->devdata;

	mutex_lock(&ar->conf_mutex);
	*state = ar->thermal.throttle_state;
	mutex_unlock(&ar->conf_mutex);

	return 0;
}

// L166–167
	if (test_bit(ATH11K_FLAG_REGISTERED, &ab->dev_flags))
		return 0;

// L215–230
void ath11k_thermal_unregister(struct ath11k_base *ab)
{
	struct ath11k *ar;
	struct ath11k_pdev *pdev;
	int i;

	for (i = 0; i < ab->num_radios; i++) {
		pdev = &ab->pdevs[i];
		ar = pdev->ar;
		if (!ar)
			continue;

		sysfs_remove_link(&ar->hw->wiphy->dev.kobj, "cooling_device");
		thermal_cooling_device_unregister(ar->thermal.cdev);
	}
}
```

**kernfs 等待活动访问者退出的条件**

```c
// L514–521
	if (kernfs_lockdep(kn)) {
		rwsem_acquire(&kn->dep_map, 0, 0, _RET_IP_);
		if (atomic_read(&kn->active) != KN_DEACTIVATED_BIAS)
			lock_contended(&kn->dep_map, _RET_IP_);
	}

	wait_event(root->deactivate_waitq,
		   atomic_read(&kn->active) == KN_DEACTIVATED_BIAS);

// L1554–1558
		 */
		kernfs_get(pos);

		kernfs_drain(pos, true);
		parent = kernfs_parent(pos);
```

**板级 Thermal HAL 读冷却状态与定时器**

```c
// L271–279
        for (const auto& [name,path]:coolers_) {
            CoolingDevice d{};
            d.name=name;
            d.type=cooler(name);
            if (!readNode(path/"cur_state",d.value) || d.value<0) {
                __android_log_print(ANDROID_LOG_ERROR,kTag,
                    "%s offline, last observation retained, no event",name.c_str());
                continue;
            }

// L303–306
    int timer=timerfd_create(CLOCK_MONOTONIC,TFD_CLOEXEC);
    const itimerspec every={{2,0},{2,0}};
    if (timer<0 || timerfd_settime(timer,0,&every,nullptr)) {
        perror("thermal timer");
```

## 四、当前候选 diff，只做离线验证

当前运行的是原版本，未刷下面的补丁。三个在机 Build ID 已与构建输入核对。ath11k 为 bc22c2b457cb4fd234ed2e342f2daef62d6f1d96，ath11k_pci 为 abdf6d81954bc579557d4f7c17c45fdd5d48642f，mac80211 为 6e0b5faf4d85fbfefe2b10bcc9117e3c5f1fa4af。对实机清单仅 ath11k.ko 将变化，119 个模块 6832 项导入零冲突，291 条配置 0 阻断、45 待审。首次断流尚未解决。补丁只处理恢复阶段的生命周期。

参考 [ath-next v3 02/13](https://lists.openwall.net/linux-kernel/2026/11/21/1375) 与 [ath-next v3 13/13](https://lkml.indiana.edu/hypermail/linux/kernel/2611.2/20176.html)。上游邮件的测试平台与本机不同，不能当作 QCA6390 真机通过。

```diff
--- a/drivers/net/wireless/ath/ath11k/core.c
+++ b/drivers/net/wireless/ath/ath11k/core.c
@@ -2042,13 +2042,16 @@
 	return 0;
 
 err_thermal_unregister:
-	ath11k_thermal_unregister(ab);
+	if (!test_bit(ATH11K_FLAG_REGISTERED, &ab->dev_flags))
+		ath11k_thermal_unregister(ab);
 err_mac_unregister:
-	ath11k_mac_unregister(ab);
+	if (!test_bit(ATH11K_FLAG_REGISTERED, &ab->dev_flags))
+		ath11k_mac_unregister(ab);
 err_dp_pdev_free:
 	ath11k_dp_pdev_free(ab);
 err_pdev_debug:
-	ath11k_debugfs_pdev_destroy(ab);
+	if (!test_bit(ATH11K_FLAG_REGISTERED, &ab->dev_flags))
+		ath11k_debugfs_pdev_destroy(ab);
 
 	return ret;
 }
@@ -2201,7 +2204,8 @@
 err_reo_cleanup:
 	ath11k_dp_pdev_reo_cleanup(ab);
 err_mac_destroy:
-	ath11k_mac_destroy(ab);
+	if (!test_bit(ATH11K_FLAG_REGISTERED, &ab->dev_flags))
+		ath11k_mac_destroy(ab);
 err_hif_stop:
 	ath11k_hif_stop(ab);
 err_wmi_detach:
@@ -2285,7 +2289,8 @@
 
 err_core_stop:
 	ath11k_core_stop(ab);
-	ath11k_mac_destroy(ab);
+	if (!test_bit(ATH11K_FLAG_REGISTERED, &ab->dev_flags))
+		ath11k_mac_destroy(ab);
 err_dp_free:
 	ath11k_dp_free(ab);
 	mutex_unlock(&ab->core_lock);
@@ -2302,7 +2307,6 @@
 	mutex_lock(&ab->core_lock);
 	ath11k_hif_irq_disable(ab);
 	ath11k_hif_ce_irq_disable(ab);
-	ath11k_thermal_unregister(ab);
 	ath11k_dp_pdev_free(ab);
 	ath11k_spectral_deinit(ab);
 	ath11k_ce_cleanup_pipes(ab);
```
