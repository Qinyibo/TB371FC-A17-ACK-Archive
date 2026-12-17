# 06 · PM8150B / SMB1396 充电能力与电流符号审查

请作为独立工程师交叉核查，仅使用本文件中的现场材料与可查证的公开上游资料。机型是联想小新 Pad Pro 12.7 2023，TB371FC / spinel，骁龙 870（SM8250-AC），AOSP 17 QPR2，ACK 6.18.65，机内 UFS 直启。截至 2026-12-15，在机组合 WR01 boot + UG01 vendor。WR01 相对 SS03 的启动包只变更 ath11k.ko。文中早期测量只代表各自版本。文件可独立阅读，你没有本机、固件或私有仓库访问权。

目标是原生、稳定、可复现、方便社区移植。只做分析，禁止操作设备、改分区或索取凭据。不要引入常驻看门脚本、固定延时、隐性回退、吞错、全局替换库、虚假能力声明、降低安全或热保护。不要建议重新开发已验通的部分。

## 首要问题

先静态审计电池电流反馈方向。电量计原始读数和 Android Health 的正负定义不同，PPS 驱动又直接读取电量计。若方向错误，哪些控制判断会误判？当前实机未启用充电泵，不能把潜在代码问题说成已出现的快充故障。

## 实测数据与边界

- MM8013 原始 current_now 充入时为负，单位 µA。对照 charge_now 趋势和 Android IHealth 回调已验证。Android 充入为正。P1H01 已在 HAL 修正两处。电池侧净功率与 USB 输入功率分别记录。
- 历史 P1V02 接电脑熄屏 180 秒，charge_now 4479→4496 mAh，原始电流均值约 −346 mA。P1H01 电脑口亮屏 60 秒 4516→4512 mAh，净 −0.62 W；熄屏 40 秒 4512→4515 mAh，净 +1.31 W。WR01 高电量、接电脑熄屏的单次采样 94%、4317 mV、−273000 µA，不能外推快充上限。
- 历史 USB-A 充电器有一次 5 V、500 mA 限流记录。外供扩展坞出现 12 V/1.58 A 固定 PD 合约，但该路径出现角色重协商，不代表平板直连充电头的实际功率。尚无可靠 PPS 直连验收。

**板级 rootdir/init.tb371fc.rc**

```text
   23      insmod /vendor/lib/modules/tb371fc_smb1396_pps.ko enable=0
```

**板级 health/main.cpp，读取与回调路径**

```cpp
   32    public:
   33      using Health::Health;
   34
   35      ndk::ScopedAStatus getCurrentNowMicroamps(int32_t* out) override {
   36          auto status = Health::getCurrentNowMicroamps(out);
   37          if (status.isOk()) *out = -*out;
   38          return status;
   39      }
   40
   41    protected:
   42      void UpdateHealthInfo(aidl::android::hardware::health::HealthInfo* info) override {
   43          info->batteryCurrentMicroamps = -info->batteryCurrentMicroamps;
   44      }
   45  };
```

**同源内核树外模块 pps/tb371fc_smb1396_pps.c 摘录**

```c
  462  	bat_psy = power_supply_get_by_name("mm8013");
  463  	usb_psy = power_supply_get_by_name("pm8150b-usb");
  486  	if (psy_get_int(bat_psy, POWER_SUPPLY_PROP_VOLTAGE_NOW, &vbat_uv) < 0 ||
  487  	    psy_get_int(bat_psy, POWER_SUPPLY_PROP_CURRENT_NOW, &ibat_ua) < 0 ||
  488  	    psy_get_int(bat_psy, POWER_SUPPLY_PROP_TEMP, &temp_dc) < 0) {
  489  		if (chip->state != CP_IDLE)
  490  			smb_stop_cp(chip, tcpm_psy, "fg_read_err", 10);
  491  		goto out_resched;
  492  	}
  493  	if (usb_psy)
  494  		psy_get_int(usb_psy, POWER_SUPPLY_PROP_VOLTAGE_NOW, &vbus_uv);
  495
  496  	vbat_mv = vbat_uv / 1000;
  497  	ibat_ma = ibat_ua / 1000;
  498  	vbus_mv = vbus_uv / 1000;
  499  	chip->last_vbat_mv = vbat_mv;
  500  	chip->last_ibat_ma = ibat_ma;
  644  	tgt_ibat = clamp(target_ibat_ma, 1500, 6000);
  645
  646  	/* CV taper near full battery */
  647  	if (vbat_mv >= SAFE_VBAT_TAPER_MV) {
  648  		if (ibat_ma < 1200) {
  649  			smb_stop_cp(chip, tcpm_psy, "cv_taper_complete", 120);
  650  			goto out_resched;
  651  		}
  652  		new_vbus = max(chip->req_vbus_mv - PPS_STEP_MV, SAFE_VBUS_MIN_MV);
  653  	} else {
  654  		new_vbus = chip->req_vbus_mv;
  655  		if ((chip->last_win_sts & DIV2_WIN_OV) || ibat_ma > tgt_ibat + 150) {
  656  			new_vbus -= PPS_STEP_MV * 2;
  657  		} else if (chip->last_win_sts & DIV2_WIN_UV) {
  658  			new_vbus += PPS_STEP_MV * 2;
  659  		} else if (!(chip->last_ilim_sts & DIV2_IN_ILIM) &&
  660  			   ibat_ma < tgt_ibat - 200) {
  661  			int step = (tgt_ibat - ibat_ma > 1000) ?
  662  				   (PPS_STEP_MV * 4) : PPS_STEP_MV;
  682  		int pwr_mw = (vbat_mv * max(ibat_ma, 0)) / 1000;
```

## 请给出可核实的审计

1. 追踪 POWER_SUPPLY_PROP_CURRENT_NOW 的单位、符号、采样失败与放电反向条件。核对上述比较成立需要的约定。哪些判断可能失去意义？哪些已有保护应保留？不要建议对所有电流取绝对值或在 HAL 再翻一次。
2. 分别说明 USB-A、C-C 固定 PD、PPS 下，怎样判断是协商、输入限流、系统负载、温控、SOC 或充电泵限制。列不改参数的最小观测点及需外接仪器的量。充电器标称功率、协商上限、实际输入和电池净充入不可混算。
3. 仅提供只读与离线验证方案。禁止开启被禁用的电荷泵、设置电流电压、修改保护阈值、直接写 PMIC 或假设某瓦数安全。没有已校验的电池规格和热设计边界时，不给快充值建议。

## 请按这个格式交付

开头给一句裁定。接着只列两个最有区分力的假设、各自的关键反证。选下一轮唯一首选实验，写清不变量、要采的字段、时钟、通过和失败条件、如何还原。给最小原生改动位置及不应修改的层。资料请链接到明确版本的上游代码或提交，前提不符时说明。缺证直接标明，区分推测、代码事实与实机事实。控制在一页以内，避免泛泛排查清单。
