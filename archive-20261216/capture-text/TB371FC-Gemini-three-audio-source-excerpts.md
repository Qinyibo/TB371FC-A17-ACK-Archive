# TB371FC 实机三段源码：供 Gemini 复核
来源：Linux 6.18.65，21:49 日志版实际编译源；只摘取相关片段。已恢复原版本和循环。
最新实测（内核秒）：55.642429 mute(0)，55.642454 init_work，55.644394 DSP start，56.022698 start rc=0，56.025420 UNMUTE rc=0，56.088772 mute(1)。现场明确没有听到短音；UNMUTE 返回离 mute(0) 请求约 383ms，离停流 63ms。不是功放出声或硬件锁钟的直接证明。播放器只有 120ms 前导静音和约 100ms 有效音。

## 1. 实验 TFA9894 codec: mute_stream / DAI ops
当前 DAI ops 没有显式设置 mute_unmute_on_trigger 和 no_capture_mute；保留原文，不补写不存在的字段。

~~~c
static int tfa98xx_mute(struct snd_soc_dai *dai, int mute, int stream)
{
	struct snd_soc_component *codec = dai->component;
	struct tfa98xx *tfa98xx = snd_soc_component_get_drvdata(codec);
	dev_dbg(&tfa98xx->i2c->dev, "%s: state: %d\n", __func__, mute);

	if (tb371fc_audio_board())
		dev_info(tfa98xx->dev, "TB371FC_TRACE: mute_stream=%d direction=%d\n", mute, stream);
	if (tb371fc_audio_board() &&
	    (tb371fc_output_locked() || stream != SNDRV_PCM_STREAM_PLAYBACK))
		return 0;

	if (mute) {
		/* stop DSP only when both playback and capture streams
		 * are deactivated
		 */
		if (stream == SNDRV_PCM_STREAM_PLAYBACK)
			tfa98xx->pstream = 0;
		else
			tfa98xx->cstream = 0;
		if (tfa98xx->pstream != 0 || tfa98xx->cstream != 0)
			return 0;

		mutex_lock(&tfa98xx_mutex);
		tfa98xx_sync_count = 0;
		mutex_unlock(&tfa98xx_mutex);

		cancel_delayed_work_sync(&tfa98xx->monitor_work);

		cancel_delayed_work_sync(&tfa98xx->init_work);
		if (tfa98xx->dsp_fw_state != TFA98XX_DSP_FW_OK)
			return 0;
		mutex_lock(&tfa98xx->dsp_lock);
		if (tb371fc_audio_board())
			tfa_dev_set_state(tfa98xx->tfa, TFA_STATE_MUTE, 0);
		tfa_dev_stop(tfa98xx->tfa);
		tfa98xx->dsp_init = TFA98XX_DSP_INIT_STOPPED;
		if (tb371fc_audio_board())
			dev_info(tfa98xx->dev, "TB371FC: supervised stream stopped; mute requested\n");
		mutex_unlock(&tfa98xx->dsp_lock);
		if (tfa98xx->flags & TFA98XX_FLAG_ADAPT_NOISE_MODE)
			cancel_delayed_work_sync(&tfa98xx->nmodeupdate_work);
	} else {
		if (stream == SNDRV_PCM_STREAM_PLAYBACK)
			tfa98xx->pstream = 1;
		else
			tfa98xx->cstream = 1;

		/* Start DSP */
#if 1
		if (tfa98xx->dsp_init != TFA98XX_DSP_INIT_PENDING)
			queue_delayed_work(tfa98xx->tfa98xx_wq,
					   &tfa98xx->init_work, 0);
#else
		tfa98xx_dsp_init(tfa98xx);
#endif //
		if (tfa98xx->flags & TFA98XX_FLAG_ADAPT_NOISE_MODE)
			queue_delayed_work(tfa98xx->tfa98xx_wq,
					   &tfa98xx->nmodeupdate_work, 0);
	}

	return 0;
}

static const struct snd_soc_dai_ops tfa98xx_dai_ops = {
	.startup = tfa98xx_startup,
	.set_fmt = tfa98xx_set_fmt,
	.set_sysclk = tfa98xx_set_dai_sysclk,
	.set_tdm_slot = tfa98xx_set_tdm_slot,
	.hw_params = tfa98xx_hw_params,
	.mute_stream = tfa98xx_mute,
};
~~~

## 2. 实验 codec: init work、出厂校准门槛与状态赋值

~~~c
static void tfa98xx_dsp_init(struct tfa98xx *tfa98xx)
{
	int ret;
	bool failed = false;
	bool reschedule = false;
	bool sync = false;

	if (tb371fc_audio_board())
		dev_info(tfa98xx->dev, "TB371FC_TRACE: init_work fw=%d init=%d pending=%d stream=%d\n",
			 tfa98xx->dsp_fw_state, tfa98xx->dsp_init,
			 tfa98xx->init_count, READ_ONCE(tfa98xx->pstream));
	if (tfa98xx->dsp_fw_state != TFA98XX_DSP_FW_OK) {
		/* pr_debug("Skipping tfa_dev_start (no FW: %d)\n", tfa98xx->dsp_fw_state); */
		return;
	}

	if (tfa98xx->dsp_init == TFA98XX_DSP_INIT_DONE) {
		/* pr_debug("Stream already started, skipping DSP power-on\n"); */
		return;
	}

	mutex_lock(&tfa98xx->dsp_lock);

	tfa98xx->dsp_init = TFA98XX_DSP_INIT_PENDING;

	if (tfa98xx->init_count < TF98XX_MAX_DSP_START_TRY_COUNT) {
		/* directly try to start DSP */
		ret = tfa98xx_tfa_start(tfa98xx, tfa98xx->profile,
					tfa98xx->vstep);
		if (ret == Tfa98xx_Error_Not_Supported) {
			tfa98xx->dsp_fw_state = TFA98XX_DSP_FW_FAIL;
			dev_err(&tfa98xx->i2c->dev, "Failed starting device\n");
			failed = true;
		} else if (ret != Tfa98xx_Error_Ok) {
			/* It may fail as we may not have a valid clock at that
			 * time, so re-schedule and re-try later.
			 */
			dev_err(&tfa98xx->i2c->dev,
				"tfa_dev_start failed! (err %d) - %d\n", ret,
				tfa98xx->init_count);
			reschedule = true;
		} else {
			sync = true;

			/* Subsystem ready, tfa init complete */
			tfa98xx->dsp_init = TFA98XX_DSP_INIT_DONE;
			dev_dbg(&tfa98xx->i2c->dev,
				"tfa_dev_start success (%d)\n",
				tfa98xx->init_count);
			/* cancel other pending init works */
			cancel_delayed_work(&tfa98xx->init_work);
			tfa98xx->init_count = 0;
		}
	} else {
		/* exceeded max number ot start tentatives, cancel start */
		dev_err(&tfa98xx->i2c->dev, "Failed starting device (%d)\n",
			tfa98xx->init_count);
		failed = true;
	}
	if (reschedule) {
		/* reschedule this init work for later */
		queue_delayed_work(tfa98xx->tfa98xx_wq, &tfa98xx->init_work,
				   msecs_to_jiffies(5));
		tfa98xx->init_count++;
	}
	if (failed) {
		tfa98xx->dsp_init = TFA98XX_DSP_INIT_FAIL;
		/* cancel other pending init works */
		cancel_delayed_work(&tfa98xx->init_work);
		tfa98xx->init_count = 0;
	}
	mutex_unlock(&tfa98xx->dsp_lock);

	if (sync) {
		/* check if all devices have started */
		bool do_sync;
		mutex_lock(&tfa98xx_mutex);

		if (tfa98xx_sync_count < tfa98xx_device_count)
			tfa98xx_sync_count++;

		do_sync = (tfa98xx_sync_count >= tfa98xx_device_count);
		mutex_unlock(&tfa98xx_mutex);

		/* when all devices have started then unmute */
		if (do_sync) {
			tfa98xx_sync_count = 0;
			list_for_each_entry(tfa98xx, &tfa98xx_device_list,
					    list) {
				mutex_lock(&tfa98xx->dsp_lock);
				ret = tfa_dev_set_state(tfa98xx->tfa,
							  TFA_STATE_UNMUTE, 0);
				if (tb371fc_audio_board())
					dev_info(tfa98xx->dev, "TB371FC_TRACE: UNMUTE returned %d\n", ret);

				/*
				 * start monitor thread to check IC status bit
				 * periodically, and re-init IC to recover if
				 * needed.
				 */
				if (!tb371fc_audio_board() && tfa98xx->tfa->dev_ops.tfa_status != NULL)
					queue_delayed_work(
						tfa98xx->tfa98xx_wq,
						&tfa98xx->monitor_work, 1 * HZ);
				mutex_unlock(&tfa98xx->dsp_lock);
			}
		}
	}

	return;
}

static void tfa98xx_dsp_init_work(struct work_struct *work)
{
	struct tfa98xx *tfa98xx =
		container_of(work, struct tfa98xx, init_work.work);

	tfa98xx_dsp_init(tfa98xx);
}

static enum tfa_error tfa98xx_tfa_start(struct tfa98xx *tfa98xx,
					int next_profile, int vstep)
{
	enum tfa_error err;
	ktime_t start_time, stop_time;
	u64 delta_time;

	if (tb371fc_audio_board()) {
		if (tb371fc_output_locked() || !READ_ONCE(tfa98xx->pstream))
			return Tfa98xx_Error_Not_Supported;
		/* Never start an automatic/rewrite calibration in this test. */
		if (tfa_dev_mtp_get(tfa98xx->tfa, TFA_MTP_OTC) != 1 ||
		    tfa_dev_mtp_get(tfa98xx->tfa, TFA_MTP_EX) != 1 ||
		    tfa_dev_mtp_get(tfa98xx->tfa, TFA_MTP_RE25) <= 0) {
			dev_err(tfa98xx->dev, "TB371FC: audition refused; no confirmed factory calibration\n");
			return Tfa98xx_Error_Not_Supported;
		}
	}

	start_time = ktime_get_boottime();
	if (tb371fc_audio_board())
		dev_info(tfa98xx->dev, "TB371FC_TRACE: DSP start enter profile=%d vstep=%d\n",
			 next_profile, vstep);
	err = tfa_dev_start(tfa98xx->tfa, next_profile, vstep);
	if (tb371fc_audio_board())
		dev_info(tfa98xx->dev, "TB371FC_TRACE: DSP start returned %d\n", err);

	if (0) {
		stop_time = ktime_get_boottime();
		delta_time = ktime_to_ns(ktime_sub(stop_time, start_time));
		do_div(delta_time, 1000);
		dev_dbg(&tfa98xx->i2c->dev,
			"tfa_dev_start(%d, %d) time = %lld us\n", next_profile,
			vstep, delta_time);
	}

	if ((err == tfa_error_ok) && (tfa98xx->set_mtp_cal)) {
		enum tfa_error err_cal;
		err_cal = tfa98xx_write_re25(tfa98xx->tfa, tfa98xx->cal_data);
		if (err_cal != tfa_error_ok) {
			pr_err("Error, setting calibration value in mtp, err=%d\n",
			       err_cal);
		} else {
			tfa98xx->set_mtp_cal = false;
			pr_info("Calibration value (%d) set in mtp\n",
				tfa98xx->cal_data);
		}
	}

	/* Check and update tap-detection state (in case of profile change) */

	/* Remove sticky bit by reading it once */
	tfa_get_noclk(tfa98xx->tfa);

	/* A cold start erases the configuration, including interrupts setting.
	 * Restore it if required
	 */
	tfa98xx_interrupt_enable(tfa98xx, true);

	return err;
}

/* tfa98xx.c lines 1217–1228 (selected context) */
{
	TfaContainer_t *container;
	enum tfa_error tfa_err;
	int container_size;
	int ret;

	tfa98xx->dsp_fw_state = TFA98XX_DSP_FW_FAIL;

	if (!data) {
		pr_err("Failed to read %s\n", fw_name);
		return;
	}

/* tfa98xx.c lines 1297–1337 (selected context) */

	/* set default profile/vstep */
	tfa98xx->profile = 0;
	tfa98xx->vstep = 0;


	tfa98xx->dsp_fw_state = TFA98XX_DSP_FW_OK;
	/* In enumeration mode, never preload or expose playback controls. */
	if (tb371fc_output_locked()) {
		dev_info(tfa98xx->dev, "TB371FC: QS file validated; DSP/output remain locked\n");
		return;
	}

	if (tb371fc_audio_board()) {
		dev_info(tfa98xx->dev, "TB371FC: QS valid; await supervised PCM before DSP start\n");
		return;
	}

	/* Only controls for master device */
	if (tfa98xx->tfa->dev_idx == 0)
		tfa98xx_create_controls(tfa98xx);


	if (tfa_is_cold(tfa98xx->tfa) == 0) {
		/* pr_debug("Warning: device 0x%.2x is still warm\n", tfa98xx->i2c->addr); */
		tfa_reset(tfa98xx->tfa);
	}

	/* Preload settings using internal clock on TFA2 */
	mutex_lock(&tfa98xx->dsp_lock);
	ret = tfa98xx_tfa_start(tfa98xx, tfa98xx->profile, tfa98xx->vstep);
	if (ret == Tfa98xx_Error_Not_Supported)
		tfa98xx->dsp_fw_state = TFA98XX_DSP_FW_FAIL;
	mutex_unlock(&tfa98xx->dsp_lock);
	tfa98xx_interrupt_enable(tfa98xx, true);
}

static void tfa98xx_container_loaded(const struct firmware *fw, void *ctx)
{
	tfa98xx_container_load_bytes(fw ? fw->data : NULL,
				     fw ? fw->size : 0, ctx);

/* tfa98xx.c lines 1349–1374 (selected context) */
	/*
	 * This one-device, locked diagnostic is attached synchronously from
	 * Android after /vendor is mounted; the normal firmware worker's
	 * initial FS root cannot see that overlay. Do not generalize this
	 * exception to active playback, other chips, or arbitrary paths.
	 */
	if (tb371fc_audio_board() && tfa98xx->i2c->addr == 0x34 &&
	    !strcmp(fw_name, "tfa98xx_QS.cnt")) {
		bytes = kernel_read_file_from_path(TB371FC_QS_PATH, 0, &data,
						  TB371FC_QS_SIZE, NULL,
						  READING_FIRMWARE);
		if (bytes != TB371FC_QS_SIZE) {
			vfree(data);
			return dev_err_probe(tfa98xx->dev, bytes < 0 ? bytes : -EBADMSG,
					     "TB371FC: verified QS path read returned %zd\n", bytes);
		}
		tfa98xx_container_load_bytes(data, bytes, tfa98xx);
		vfree(data);
		return tfa98xx->dsp_fw_state == TFA98XX_DSP_FW_OK ? 0 : -EBADMSG;
	}

	tfa98xx->dsp_fw_state = TFA98XX_DSP_FW_PENDING;

	return request_firmware_nowait(THIS_MODULE, FW_ACTION_HOTPLUG, fw_name,
				       tfa98xx->dev, GFP_KERNEL, tfa98xx,
				       tfa98xx_container_loaded);

/* tfa98xx.c lines 2044–2056 (selected context) */
	}

	tfa98xx = devm_kzalloc(&i2c->dev, sizeof(struct tfa98xx), GFP_KERNEL);
	if (tfa98xx == NULL)
		return -ENOMEM;

	tfa98xx->dev = &i2c->dev;
	tfa98xx->i2c = i2c;
	tfa98xx->dsp_init = TFA98XX_DSP_INIT_STOPPED;
	tfa98xx->rate = 48000; /* init to the default sample rate (48kHz) */
	tfa98xx->tfa = NULL;

	tfa98xx->regmap = devm_regmap_init_i2c(i2c, &tfa98xx_regmap);
~~~

## 3. 实验 machine dai-link、hw_params 与原厂对照
该测试 machine 模块没有自定义 .trigger；入口使用 Q6 CPU DAI。下面附完整本地 machine 源码，避免脱离上下文。

~~~c
// SPDX-License-Identifier: GPL-2.0-only
/* TB371FC 0x34 supervised playback machine; closed by default. */
#include <dt-bindings/sound/qcom,q6asm.h>
#include <dt-bindings/sound/qcom,q6dsp-lpass-ports.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/sched.h>
#include <sound/pcm_params.h>
#include <dt-bindings/sound/qcom,q6afe.h>
#include <linux/platform_device.h>
#include <sound/soc.h>
#include "qdsp6/q6afe.h"

#define APR_PATH "/soc@0/remoteproc@17300000/glink-edge/apr"
#define AMP_PATH "/soc@0/geniqup@8c0000/i2c@884000/"
static const char * const amp_node_names[] = {
 AMP_PATH "tfa98xx@34",
};
static const char * const disabled_amp_names[] = {
 AMP_PATH "tfa98xx@35", AMP_PATH "tfa98xx@36", AMP_PATH "tfa98xx@37",
};
static struct device_node *amp_node[ARRAY_SIZE(amp_node_names)];
static struct snd_soc_dai_link_component amp[ARRAY_SIZE(amp_node_names)];
static struct platform_device *pdev;
static struct device_node *asm_node, *afe_node, *adm_node;
static struct snd_soc_dai_link_component fe_cpu, fe_platform, be_cpu, be_platform;

static bool permit_test_pcm;
module_param(permit_test_pcm, bool, 0400);
MODULE_PARM_DESC(permit_test_pcm, "Permit a foreground supervised 0x34-only test PCM");
static const unsigned int tb_slot_offsets[] = {0, 4, 8, 12};

static int tb_fe_startup(struct snd_pcm_substream *s)
{
 int rc;
 if (!permit_test_pcm || strcmp(current->comm, "tb371fc-beep") ||
     s->stream != SNDRV_PCM_STREAM_PLAYBACK) {
  pr_info_ratelimited("TB371FC_PCM: FE blocked opt=%d task=%s stream=%d\n",
                      permit_test_pcm, current->comm, s->stream);
  return -EPERM;
 }
 rc = snd_pcm_hw_constraint_single(s->runtime, SNDRV_PCM_HW_PARAM_RATE, 48000);
 if (rc < 0) { pr_warn("TB371FC_PCM: FE rate constraint rc=%d\n", rc); return rc; }
 rc = snd_pcm_hw_constraint_single(s->runtime, SNDRV_PCM_HW_PARAM_CHANNELS, 4);
 if (rc < 0) { pr_warn("TB371FC_PCM: FE channel constraint rc=%d\n", rc); return rc; }
 rc = snd_pcm_hw_constraint_mask64(s->runtime, SNDRV_PCM_HW_PARAM_FORMAT,
                                    SNDRV_PCM_FMTBIT_S16_LE);
 if (rc < 0) { pr_warn("TB371FC_PCM: FE format constraint rc=%d\n", rc); return rc; }
 pr_info("TB371FC_PCM: FE startup allowed task=%s\n", current->comm);
 return 0;
}

static int tb_be_fixup(struct snd_soc_pcm_runtime *rtd, struct snd_pcm_hw_params *p)
{
 struct snd_interval *r = hw_param_interval(p, SNDRV_PCM_HW_PARAM_RATE);
 struct snd_interval *c = hw_param_interval(p, SNDRV_PCM_HW_PARAM_CHANNELS);
 struct snd_mask *fmt = hw_param_mask(p, SNDRV_PCM_HW_PARAM_FORMAT);
 r->min = r->max = 48000;
 c->min = c->max = 4;
 snd_mask_none(fmt);
 snd_mask_set_format(fmt, SNDRV_PCM_FORMAT_S32_LE);
 return permit_test_pcm ? 0 : -EPERM;
}

static int tb_be_params(struct snd_pcm_substream *s, struct snd_pcm_hw_params *p)
{
 struct snd_soc_dai *cpu = snd_soc_rtd_to_cpu(snd_soc_substream_to_rtd(s), 0);
 int ret;

 if (!permit_test_pcm || cpu->id != PRIMARY_TDM_RX_0 ||
     s->stream != SNDRV_PCM_STREAM_PLAYBACK ||
     params_rate(p) != 48000 || params_channels(p) != 4 ||
     params_format(p) != SNDRV_PCM_FORMAT_S32_LE)
  return -EPERM;
 ret = snd_soc_dai_set_tdm_slot(cpu, 0, 0xf, 4, 32);
 if (ret) return ret;
 ret = snd_soc_dai_set_channel_map(cpu, 0, NULL, 4, tb_slot_offsets);
 if (ret) return ret;
 ret = snd_soc_dai_set_sysclk(cpu, Q6AFE_LPASS_CLK_ID_PRI_TDM_IBIT,
                            6144000, SNDRV_PCM_STREAM_PLAYBACK);
 pr_info("TB371FC_PCM: BE clock rc=%d\n", ret);
 return ret;
}

static int tb_be_free(struct snd_pcm_substream *s)
{
 struct snd_soc_dai *cpu = snd_soc_rtd_to_cpu(snd_soc_substream_to_rtd(s), 0);
 return snd_soc_dai_set_sysclk(cpu, Q6AFE_LPASS_CLK_ID_PRI_TDM_IBIT,
                               0, SNDRV_PCM_STREAM_PLAYBACK);
}

static const struct snd_soc_ops tb_fe_ops = { .startup = tb_fe_startup };
static const struct snd_soc_ops tb_be_ops = {
 .hw_params = tb_be_params,
 .hw_free = tb_be_free,
};

static struct snd_soc_dai_link links[] = {
 {
  .id = MSM_FRONTEND_DAI_MULTIMEDIA1, .name = "MultiMedia1",
  .stream_name = "MultiMedia1", .cpus = &fe_cpu, .num_cpus = 1,
  .platforms = &fe_platform, .num_platforms = 1,
  .codecs = &snd_soc_dummy_dlc, .num_codecs = 1,
  .dynamic = 1, .playback_only = 1, .nonatomic = 1, .ops = &tb_fe_ops,
 },
 {
  .id = PRIMARY_TDM_RX_0, .name = "Primary TDM RX enumeration",
  .stream_name = "Primary TDM RX enumeration", .cpus = &be_cpu, .num_cpus = 1,
  .platforms = &be_platform, .num_platforms = 1,
  .codecs = amp, .num_codecs = ARRAY_SIZE(amp),
  .no_pcm = 1, .playback_only = 1, .nonatomic = 1, .ops = &tb_be_ops, .be_hw_params_fixup = tb_be_fixup,
 },
};
static struct snd_soc_card card = {
 .name = "TB371FC-First-TFA9894-Listen",
 .driver_name = "tb371fc-physical-audit",
 .owner = THIS_MODULE,
 .dai_link = links,
 .num_links = ARRAY_SIZE(links),
};
static int named_dai(struct snd_soc_dai_link_component *cpu,
  struct device_node *node, unsigned int id)
{
 struct of_phandle_args args = {.np = node, .args_count = 1, .args = {id}};
 cpu->of_node = node;
 return snd_soc_get_dai_name(&args, &cpu->dai_name);
}
static void put_nodes(void)
{
 unsigned int i;
 for (i = 0; i < ARRAY_SIZE(amp_node); i++)
  of_node_put(amp_node[i]);
 of_node_put(adm_node);
 of_node_put(afe_node);
 of_node_put(asm_node);
}
static int __init tb371fc_live_card_init(void)
{
 unsigned int i;
 int ret = -ENODEV;
 if (!of_machine_is_compatible("lenovo,tb371fc") &&
     !of_machine_is_compatible("lenovo,spinel"))
  return -ENODEV;

 for (i = 0; i < ARRAY_SIZE(disabled_amp_names); i++) {
  struct device_node *node = of_find_node_by_path(disabled_amp_names[i]);
  bool disabled = node && !of_device_is_available(node);

  of_node_put(node);
  if (!disabled)
   return -EPERM;
 }

 asm_node = of_find_node_by_path(APR_PATH "/service@7/dais");
 afe_node = of_find_node_by_path(APR_PATH "/service@4/dais");
 adm_node = of_find_node_by_path(APR_PATH "/service@8/routing");
 if (!asm_node || !afe_node || !adm_node)
  goto fail;
 ret = named_dai(&fe_cpu, asm_node, MSM_FRONTEND_DAI_MULTIMEDIA1);
 if (ret)
  goto fail;
 ret = named_dai(&be_cpu, afe_node, PRIMARY_TDM_RX_0);
 if (ret)
  goto fail;
 for (i = 0; i < ARRAY_SIZE(amp_node); i++) {
  amp_node[i] = of_find_node_by_path(amp_node_names[i]);
  if (!amp_node[i] || !of_device_is_available(amp_node[i]) ||
      !of_device_is_compatible(amp_node[i], "nxp,tfa9894")) {
   ret = -ENODEV;
   goto fail;
  }
  ret = named_dai(&amp[i], amp_node[i], 0);
  if (ret)
   goto fail;
 }
 fe_platform.of_node = asm_node;
 be_platform.of_node = adm_node;

 pdev = platform_device_register_simple("tb371fc-q6-enumeration", PLATFORM_DEVID_NONE, NULL, 0);
 if (IS_ERR(pdev)) {
  ret = PTR_ERR(pdev);
  goto fail;
 }
 card.dev = &pdev->dev;
 ret = snd_soc_register_card(&card);
 if (ret) {
  platform_device_unregister(pdev);
  goto fail;
 }
 pr_info("TB371FC_Q6_ENUM: first physical sound card registered; playback gate enforced\n");
 return 0;
fail:
 put_nodes();
 return ret;
}
static void __exit tb371fc_live_card_exit(void)
{
 snd_soc_unregister_card(&card);
 platform_device_unregister(pdev);
 put_nodes();
}
module_init(tb371fc_live_card_init);
module_exit(tb371fc_live_card_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("TB371FC native 0x34-only ASoC preflight, playback unconditionally blocked");
~~~

### 3a. 试音 boot 镜像提取的 FDT
FDT SHA256 67ed86bf3c7477067680e4c05b6d33e7bcc7c1eb592eaaf4d55a21e85b4d23ce

~~~dts
tfa98xx@34 {
					reset-polarity = <0x01>;
					reset-gpios = <0x4a 0x73 0x00>;
					reg = <0x34>;
					sound-name-prefix = "Primary Left";
					#sound-dai-cells = <0x01>;
					status = "okay";
					compatible = "nxp,tfa9894\0tfa,tfa98xx";
				};

				tfa98xx@35 {
					reset-polarity = <0x01>;
					reset-gpios = <0x4a 0x75 0x00>;
					reg = <0x35>;
					sound-name-prefix = "Primary Right";
					#sound-dai-cells = <0x01>;
					status = "disabled";
					compatible = "nxp,tfa9894\0tfa,tfa98xx";
				};

				tfa98xx@36 {
					reset-polarity = <0x01>;
					reset-gpios = <0x4a 0x76 0x00>;
					reg = <0x36>;
					sound-name-prefix = "Secondary Left";
					#sound-dai-cells = <0x01>;
					status = "disabled";
					compatible = "nxp,tfa9894\0tfa,tfa98xx";
				};

				tfa98xx@37 {
					reset-polarity = <0x01>;
					reset-gpios = <0x4a 0x74 0x00>;
					reg = <0x37>;
					sound-name-prefix = "Secondary Right";
					#sound-dai-cells = <0x01>;
					status = "disabled";
					compatible = "nxp,tfa9894\0tfa,tfa98xx";
				};
~~~

实验 APR AFE service@4 节点：

~~~dts
service@4 {
						compatible = "qcom,q6afe";
						reg = <0x04>;
						qcom,protection-domain = "avs/audio\0msm/adsp/audio_pd";

						dais {
							phandle = <0x110>;
							compatible = "qcom,q6afe-dais";
							#address-cells = <0x01>;
							#size-cells = <0x00>;
							#sound-dai-cells = <0x01>;

							dai@18 {
								qcom,tdm-data-align = <0x00>;
								qcom,tdm-data-delay = <0x01>;
								qcom,tdm-invert-sync = <0x01>;
								qcom,tdm-data-out = <0x00>;
								qcom,tdm-sync-src = <0x01>;
								qcom,tdm-sync-mode = <0x00>;
								reg = <0x18>;
							};
						};

						clock-controller {
							compatible = "qcom,q6afe-clocks";
							#clock-cells = <0x02>;
							phandle = <0x66>;
						};
					};
~~~

实验版中与 primary TDM/MI2S 名称匹配的节点及 phandle 引用。PRI MI2S 名称不证明被当前 TDM BE 使用；没有把其视为已验证的原厂引脚等价项。

~~~dts
pri-mi2s-active-state {
			pri-mi2s-active-state {

				sclk-pins {
					pins = "gpio138";
					function = "mi2s0_sck";
					drive-strength = <0x08>;
					bias-disable;
				};

				ws-pins {
					pins = "gpio141";
					function = "mi2s0_ws";
					drive-strength = <0x08>;
					output-high;
				};

				data0-pins {
					pins = "gpio139";
					function = "mi2s0_data0";
					drive-strength = <0x08>;
					bias-disable;
					output-high;
				};

				data1-pins {
					pins = "gpio140";
					function = "mi2s0_data1";
					drive-strength = <0x08>;
					output-high;
				};
			};
~~~

### 3b. 原厂 4.19 test-246 实机 runtime FDT
FDT SHA256 d3c4cb61193ffa8b0ed4cd7e592a6071b9ffbfddf027cbaf0f73dc0d796909fa

~~~dts
tfa98xx@34 {
				compatible = "tfa,tfa98xx";
				reg = <0x34>;
				reset-gpio = <0x65 0x73 0x00>;
			};
		qcom,msm-dai-tdm-pri-rx {
			compatible = "qcom,msm-dai-tdm";
			qcom,msm-cpudai-tdm-group-id = <0x9100>;
			qcom,msm-cpudai-tdm-group-num-ports = <0x01>;
			qcom,msm-cpudai-tdm-group-port-id = <0x9000>;
			qcom,msm-cpudai-tdm-clk-rate = <0x5dc000>;
			qcom,msm-cpudai-tdm-clk-internal = <0x01>;
			qcom,msm-cpudai-tdm-sync-mode = <0x00>;
			qcom,msm-cpudai-tdm-sync-src = <0x01>;
			qcom,msm-cpudai-tdm-data-out = <0x00>;
			qcom,msm-cpudai-tdm-invert-sync = <0x01>;
			qcom,msm-cpudai-tdm-data-delay = <0x01>;
			phandle = <0x606>;

			qcom,msm-dai-q6-tdm-pri-rx-0 {
				compatible = "qcom,msm-dai-q6-tdm";
				qcom,msm-cpudai-tdm-dev-id = <0x9000>;
				qcom,msm-cpudai-tdm-data-align = <0x00>;
				phandle = <0x308>;
			};
		};
		qcom,msm-dai-tdm-pri-tx {
			compatible = "qcom,msm-dai-tdm";
			qcom,msm-cpudai-tdm-group-id = <0x9101>;
			qcom,msm-cpudai-tdm-group-num-ports = <0x01>;
			qcom,msm-cpudai-tdm-group-port-id = <0x9001>;
			qcom,msm-cpudai-tdm-clk-rate = <0x5dc000>;
			qcom,msm-cpudai-tdm-clk-internal = <0x01>;
			qcom,msm-cpudai-tdm-sync-mode = <0x00>;
			qcom,msm-cpudai-tdm-sync-src = <0x01>;
			qcom,msm-cpudai-tdm-data-out = <0x00>;
			qcom,msm-cpudai-tdm-invert-sync = <0x01>;
			qcom,msm-cpudai-tdm-data-delay = <0x01>;
			phandle = <0x607>;

			qcom,msm-dai-q6-tdm-pri-tx-0 {
				compatible = "qcom,msm-dai-q6-tdm";
				qcom,msm-cpudai-tdm-dev-id = <0x9001>;
				qcom,msm-cpudai-tdm-data-align = <0x00>;
				phandle = <0x309>;
			};
		};
			pri_tdm_clk {

				pri_tdm_clk_sleep {
					phandle = <0x433>;

					mux {
						pins = "gpio138";
						function = "gpio";
					};

					config {
						pins = "gpio138";
						drive-strength = <0x02>;
						bias-pull-down;
						input-enable;
					};
				};

				pri_tdm_clk_active {
					phandle = <0x434>;

					mux {
						pins = "gpio138";
						function = "mi2s0_sck";
					};

					config {
						pins = "gpio138";
						drive-strength = <0x08>;
						bias-disable;
						output-high;
					};
				};
			};

			pri_tdm_sync {

				pri_tdm_sync_sleep {
					phandle = <0x435>;

					mux {
						pins = "gpio141";
						function = "gpio";
					};

					config {
						pins = "gpio141";
						drive-strength = <0x02>;
						bias-pull-down;
						input-enable;
					};
				};

				pri_tdm_sync_active {
					phandle = <0x436>;

					mux {
						pins = "gpio141";
						function = "mi2s0_ws";
					};

					config {
						pins = "gpio141";
						drive-strength = <0x08>;
						bias-disable;
						output-high;
					};
				};
			};

			pri_tdm_din {

				pri_tdm_din_sleep {
					phandle = <0x437>;

					mux {
						pins = "gpio139";
						function = "gpio";
					};

					config {
						pins = "gpio139";
						drive-strength = <0x02>;
						bias-pull-down;
						input-enable;
					};
				};

				pri_tdm_din_active {
					phandle = <0x438>;

					mux {
						pins = "gpio139";
						function = "mi2s0_data0";
					};

					config {
						pins = "gpio139";
						drive-strength = <0x08>;
						bias-disable;
					};
				};
			};

			pri_tdm_dout {

				pri_tdm_dout_sleep {
					phandle = <0x439>;

					mux {
						pins = "gpio140";
						function = "gpio";
					};

					config {
						pins = "gpio140";
						drive-strength = <0x02>;
						bias-pull-down;
						input-enable;
					};
				};

				pri_tdm_dout_active {
					phandle = <0x43a>;

					mux {
						pins = "gpio140";
						function = "mi2s0_data1";
					};

					config {
						pins = "gpio140";
						drive-strength = <0x08>;
						bias-disable;
					};
				};
			};
~~~
