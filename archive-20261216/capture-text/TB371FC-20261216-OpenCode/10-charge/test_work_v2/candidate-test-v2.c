#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <stddef.h>
#include <string.h>
#include <errno.h>
#include <assert.h>
typedef uint8_t u8;
struct mutex {int held;}; struct work_struct {int event;}; struct delayed_work {struct work_struct work;};
struct power_supply {int index;};
#define BIT(i) (1u<<(i))
#define GENMASK(h,l) ((~0UL<<(l)) & (~0UL>>(63-(h))))
#define module_param(...)
#define MODULE_PARM_DESC(...)
#define container_of(p,t,m) ((t*)((char*)(p)-offsetof(t,m)))
#define min(a,b) ((a)<(b)?(a):(b))
#define max(a,b) ((a)>(b)?(a):(b))
#define clamp(a,b,c) min(max((a),(b)),(c))
static int lock_held;
#define DEFINE_MUTEX(x) struct mutex x
#define mutex_lock(m) do { assert(!(m)->held); (m)->held=1; lock_held++; } while(0)
#define mutex_unlock(m) do { assert((m)->held); (m)->held=0; assert(lock_held>0); lock_held--; } while(0)
#define dev_info(dev, ...) do { if (0) fprintf(stderr, __VA_ARGS__); (void)(dev); } while(0)
#define dev_err(dev, ...) do { if (0) fprintf(stderr, __VA_ARGS__); (void)(dev); } while(0)
#define dev_warn(dev, ...) do { if (0) fprintf(stderr, __VA_ARGS__); (void)(dev); } while(0)
#define dev_warn_ratelimited(dev, ...) do { if (0) fprintf(stderr, __VA_ARGS__); (void)(dev); } while(0)
#define dev_err_ratelimited(dev, ...) do { if (0) fprintf(stderr, __VA_ARGS__); (void)(dev); } while(0)
#define power_supply_changed(...)
#define __pm_stay_awake(...)
#define __pm_relax(...)
#define schedule_delayed_work(...)
#define DRV_NAME "tb371fc_smb1396_pps"

/* SMB1396 I2C-PMIC registers (16-bit big-endian address, 8-bit value) */
#define SMB1396_REVID_TYPE_REG		0x0104
#define SMB1396_REVID_SUBTYPE_REG	0x0105
#define SMB1396_PERPH0_TYPE_REG		0x2604
#define SMB1396_PERPH0_SUBTYPE_REG	0x2605
#define SMB1396_INPUT_STATUS_REG	0x2609
#define SMB1396_PERPH0_INT_RT_STS	0x2610

#define SMB1396_MISC_SUSPEND_REG	0x2630
#define SMB1396_MISC_SL_SWITCH_EN_REG	0x2631
#define   EN_SLAVE			BIT(1)
#define   EN_SWITCHER			BIT(0)

#define SMB1396_MISC_DIV2_3LVL_CTRL_REG	0x2632
#define   EN_DIV2_CP			BIT(2)

#define SMB1396_MISC_CFG0_REG		0x2634
#define   SW_EN_SWITCHER_BIT		BIT(3)
#define   CFG_DIS_FPF_IREV_BIT		BIT(1)

#define SMB1396_MISC_CFG1_REG		0x2635
#define   OP_MODE_COMBO			0x02

#define SMB1396_PERPH0_MISC_CFG2_REG	0x2636
#define   CFG_TEMP_PIN_ITEMP		BIT(1)

#define SMB1396_NOLOCK_SPARE_REG	0x2637
#define   DIV2_WIN_UV_SEL_BIT		BIT(4)

#define SMB1396_MODE_STATUS_REG		0x2641
#define   PRE_EN_DCDC			BIT(6)
#define   MODE_DIV2_EN			BIT(3)
#define   MODE_DCDC_EN			BIT(0)

#define SMB1396_WIN_STATUS_REG		0x2642
#define   DIV2_WIN_OV			BIT(1)
#define   DIV2_WIN_UV			BIT(0)

#define SMB1396_VIN_STATUS_REG		0x2643
#define   USB_IN_OVLO			BIT(3)
#define   USB_IN_UVLO			BIT(1)

#define SMB1396_FAULT_STATUS_REG	0x2644
#define   FAULT_VOUT_UV_LATCH		BIT(4)
#define   FAULT_DIV2_IREV_LATCH		BIT(2)
#define   FAULT_TEMP_SHDWN		BIT(1)
#define   FAULT_CFLY_HARD_LATCH		BIT(0)

#define SMB1396_ILIM_STATUS_REG		0x2646
#define   DIV2_IN_ILIM			BIT(0)

#define SMB1396_DIV2_PROTECTION_REG	0x2656
#define   DIV2_WIN_OV_SEL_MASK		GENMASK(1, 0)
#define   WIN_OV_500_MV			0x03

#define SMB1396_IIN_SS_DAC_TARGET_REG	0x2669
#define   IIN_SS_DAC_VALUE_MASK		GENMASK(6, 0)
#define   IIN_STEP_MA			50

#define SMB1396_PERPH0_DIV2_REF_CFG	0x2671
#define   CFG_IREV_REF_BIT		BIT(2)

#define SMB1396_SSUPLY_TEMP_CTRL_REG	0x2683
#define   SEL_OUT_TEMP_MAX_MASK		GENMASK(7, 5)
#define   SEL_OUT_VTEMP			(1 << 5)

/* TCPM power_supply online state enum values (from drivers/usb/typec/tcpm/tcpm.c) */
#define TCPM_PSY_OFFLINE		0
#define TCPM_PSY_FIXED_ONLINE		1
#define TCPM_PSY_PPS_ONLINE		2

/* Safety bounds matching TB371FC stock DTBO (FV_MAX=4.49V, FCC_MAX=6.0A) */
#define SAFE_VBAT_MIN_MV		3400
#define SAFE_VBAT_ENTER_MAX_MV		4360
#define SAFE_VBAT_TAPER_MV		4420
#define SAFE_VBAT_CUTOFF_MV		4470
#define SAFE_TEMP_MIN_DECI_C		120	/* 12.0 C */
#define SAFE_TEMP_MAX_DECI_C		435	/* 43.5 C */
#define SAFE_TEMP_CUTOFF_DECI_C		450	/* 45.0 C */
#define SAFE_VBUS_MIN_MV		7000
#define SAFE_VBUS_MAX_MV		10800
#define PPS_STEP_MV			20

/* Opt in only after board qualification. */
static bool enable;
MODULE_PARM_DESC(enable, "Enable SMB1396 2:1 PPS 35W fast charging");

static int target_ibat_ma = 5800;
module_param(target_ibat_ma, int, 0644);
MODULE_PARM_DESC(target_ibat_ma, "Target battery charge current in mA (max 6000)");

static int max_iin_ma = 3600;
module_param(max_iin_ma, int, 0644);
MODULE_PARM_DESC(max_iin_ma, "Max SMB1396 input current limit in mA (max 4000)");

static int i2c_bus = 16;
module_param(i2c_bus, int, 0444);
MODULE_PARM_DESC(i2c_bus, "I2C bus number for SMB1396 when auto-attaching (default 16)");

enum cp_state {
	CP_IDLE = 0,
	CP_STARTING,
	CP_ACTIVE,
	CP_STOPPING,
	CP_COOLDOWN,
};

enum smb_hw_state {
	SMB_HW_UNINIT = 0,
	SMB_HW_INIT_FAILED,
	SMB_HW_READY,
};

struct tb371fc_smb1396 {
	struct i2c_client *client;
	struct regmap *regmap;
	struct mutex lock;
	struct delayed_work poll_work;
	struct power_supply *cp_psy;
	struct wakeup_source *ws;
	bool ws_held;

	enum cp_state state;
	bool switcher_en;
	bool pps_unsupported;
	enum smb_hw_state hw_state;
	bool was_disabled;
	const char *stop_reason;
	int req_vbus_mv;
	int req_ibus_ma;
	int cooldown_ticks;
	int log_ticks;
	int vbus_low_ticks;

	/* Last telemetry for sysfs & logging */
	int last_vbat_mv;
	int last_ibat_ma;
	int last_vbus_mv;
	int last_temp_dc;
	u8 last_mode_sts;
	u8 last_win_sts;
	u8 last_vin_sts;
	u8 last_fault_sts;
	u8 last_ilim_sts;
};

static DEFINE_MUTEX(enable_lock);

struct device { int dummy; };
struct i2c_client { struct device dev; };
static int updates, cancel_calls, msleep_calls, wup_unreg_calls;
enum {POWER_SUPPLY_PROP_ONLINE,POWER_SUPPLY_PROP_USB_TYPE,POWER_SUPPLY_PROP_VOLTAGE_NOW,POWER_SUPPLY_PROP_CURRENT_NOW,POWER_SUPPLY_PROP_TEMP,POWER_SUPPLY_PROP_VOLTAGE_MAX,POWER_SUPPLY_PROP_CURRENT_MAX,POWER_SUPPLY_USB_TYPE_PD,POWER_SUPPLY_USB_TYPE_PD_PPS};
static struct power_supply tcp={0},bat={1},usb={2};
static int raw,vbat,temp,vbus,contract,errprop,errset,errreg,sw,reads,writes,last,ilim,limit,errdac;
static struct power_supply *find_tcpm_psy(void){return &tcp;}
static struct power_supply *power_supply_get_by_name(const char *s){return strcmp(s,"mm8013")?&usb:&bat;}
#define power_supply_put(p) ((void)(p))
#define i2c_get_clientdata(c) ((struct tb371fc_smb1396 *)(c))
static void cancel_delayed_work_sync(struct delayed_work *d){assert(!lock_held);cancel_calls++;}
static void msleep(unsigned int ms){msleep_calls++;}
static void wakeup_source_unregister(void *ws){wup_unreg_calls++;}
static int psy_get_int(struct power_supply *p,int prop,int *out){
 if(prop+100*p->index==errprop)return -EIO;
 switch(prop){
 case POWER_SUPPLY_PROP_ONLINE:*out=contract;break;
 case POWER_SUPPLY_PROP_USB_TYPE:*out=POWER_SUPPLY_USB_TYPE_PD_PPS;break;
 case POWER_SUPPLY_PROP_CURRENT_NOW:*out=raw;break;
 case POWER_SUPPLY_PROP_VOLTAGE_NOW:*out=(p==&bat?vbat:vbus)*1000;break;
 case POWER_SUPPLY_PROP_VOLTAGE_MAX:*out=limit;break;
 case POWER_SUPPLY_PROP_CURRENT_MAX:*out=3000000;break;
 case POWER_SUPPLY_PROP_TEMP:*out=temp;break;
 default:abort();}
 return 0;
}
static int psy_set_int(struct power_supply *p,int prop,int v){
 if(prop==errset)return -EIO;
 if(prop==POWER_SUPPLY_PROP_ONLINE)contract=v;
 if(prop==POWER_SUPPLY_PROP_VOLTAGE_NOW){writes++;last=v/1000;}
 return 0;
}
static int smb_read(struct tb371fc_smb1396 *c,int reg,u8 *out){
 reads++;if(reg==errreg)return -EIO;
 if(reg==SMB1396_REVID_TYPE_REG)*out=0x51;
 else if(reg==SMB1396_REVID_SUBTYPE_REG)*out=0x35;
 else if(reg==SMB1396_PERPH0_SUBTYPE_REG)*out=0x79;
 else if(reg==SMB1396_MISC_SL_SWITCH_EN_REG)*out=sw?EN_SWITCHER:0;
 else if(reg==SMB1396_ILIM_STATUS_REG)*out=ilim;
 else *out=0;
 return 0;
}
static int smb_update(struct tb371fc_smb1396 *c,int reg,int mask,int v){
 updates++;
 if(reg==SMB1396_MISC_SL_SWITCH_EN_REG)sw=(v&mask)?1:0;
 return 0;
}
static int smb_set_iin_ma(struct tb371fc_smb1396 *c,int v){return errdac;}
static int smb_set_switcher(struct tb371fc_smb1396 *c,bool on){sw=on;c->switcher_en=on;return 0;}
static int smb_confirm_switcher_off(struct tb371fc_smb1396 *chip, u8 *mode);

static int smb_hw_rollback(struct tb371fc_smb1396 *chip)
{
	u8 mode = 0;
	int rc;

	rc = smb_confirm_switcher_off(chip, &mode);
	if (rc)
		dev_err_ratelimited(&chip->client->dev,
				    "SMB1396 init rollback failed: switcher off unconfirmed mode=0x%02x rc=%d\n",
				    mode, rc);
	return rc;
}

static int smb_hw_init_locked(struct tb371fc_smb1396 *chip)
{
	u8 rev_type = 0, rev_sub = 0, p0_sub = 0;
	int rc;

	rc = smb_read(chip, SMB1396_REVID_TYPE_REG, &rev_type);
	if (rc)
		return rc;
	rc = smb_read(chip, SMB1396_REVID_SUBTYPE_REG, &rev_sub);
	if (rc)
		return rc;
	rc = smb_read(chip, SMB1396_PERPH0_SUBTYPE_REG, &p0_sub);
	if (rc)
		return rc;

	dev_info(&chip->client->dev,
		 "Detected SMB1396: revid=0x%02x/0x%02x perph0_sub=0x%02x\n",
		 rev_type, rev_sub, p0_sub);

	if (rev_type != 0x51 || p0_sub != 0x79) {
		dev_err(&chip->client->dev, "Unexpected chip ID, aborting\n");
		return -ENODEV;
	}

	/* Ensure switcher is OFF before configuration */
	rc = smb_set_switcher(chip, false);
	if (rc)
		return rc;

	/* Window (Vin/2 - Vout) OV = 500mV, UV = 10mV */
	rc = smb_update(chip, SMB1396_DIV2_PROTECTION_REG,
			DIV2_WIN_OV_SEL_MASK, WIN_OV_500_MV);
	if (rc)
		return rc;
	rc = smb_update(chip, SMB1396_NOLOCK_SPARE_REG,
			DIV2_WIN_UV_SEL_BIT, 0);
	if (rc)
		return rc;

	/* VTEMP output and 200mA IREV protection */
	rc = smb_update(chip, SMB1396_SSUPLY_TEMP_CTRL_REG,
			SEL_OUT_TEMP_MAX_MASK, SEL_OUT_VTEMP);
	if (rc)
		return rc;
	rc = smb_update(chip, SMB1396_PERPH0_MISC_CFG2_REG,
			CFG_TEMP_PIN_ITEMP, 0);
	if (rc)
		return rc;
	rc = smb_update(chip, SMB1396_PERPH0_DIV2_REF_CFG,
			CFG_IREV_REF_BIT, 0);
	if (rc)
		return rc;

	/* DIV2 charge pump mode + register-controlled switcher */
	rc = smb_update(chip, SMB1396_MISC_DIV2_3LVL_CTRL_REG, 0xff, EN_DIV2_CP);
	if (rc)
		return rc;
	rc = smb_update(chip, SMB1396_MISC_CFG1_REG, 0xff, OP_MODE_COMBO);
	if (rc)
		return rc;
	rc = smb_update(chip, SMB1396_MISC_CFG0_REG,
			CFG_DIS_FPF_IREV_BIT | SW_EN_SWITCHER_BIT,
			SW_EN_SWITCHER_BIT);
	if (rc)
		return rc;

	/* Clear USB suspend if set */
	rc = smb_update(chip, SMB1396_MISC_SUSPEND_REG, 0x03, 0x00);
	if (rc)
		return rc;

	rc = smb_set_iin_ma(chip, clamp(max_iin_ma, 1000, 4000));
	return rc;
}

static int smb_hw_init(struct tb371fc_smb1396 *chip)
{
	int rc = smb_hw_init_locked(chip);

	if (rc) {
		chip->hw_state = SMB_HW_INIT_FAILED;
		smb_hw_rollback(chip);
		return rc;
	}
	chip->hw_state = SMB_HW_READY;
	return 0;
}

static int smb_confirm_switcher_off(struct tb371fc_smb1396 *chip, u8 *mode)
{
	u8 control;
	int rc;

	/* Keep the last known state until the hardware confirms shutdown. */
	rc = smb_update(chip, SMB1396_MISC_SL_SWITCH_EN_REG, EN_SWITCHER, 0);
	if (rc)
		return rc;
	rc = smb_read(chip, SMB1396_MISC_SL_SWITCH_EN_REG, &control);
	if (rc)
		return rc;
	rc = smb_read(chip, SMB1396_MODE_STATUS_REG, mode);
	if (rc)
		return rc;
	if ((control & EN_SWITCHER) || (*mode & PRE_EN_DCDC))
		return -EAGAIN;

	chip->switcher_en = false;
	return 0;
}

static int smb_confirm_fixed_pd(struct power_supply *tcpm_psy, int *online)
{
	int rc;

	rc = psy_get_int(tcpm_psy, POWER_SUPPLY_PROP_ONLINE, online);
	if (rc)
		return rc;
	if (*online == TCPM_PSY_PPS_ONLINE) {
		rc = psy_set_int(tcpm_psy, POWER_SUPPLY_PROP_ONLINE,
				 TCPM_PSY_FIXED_ONLINE);
		if (rc)
			return rc;
		rc = psy_get_int(tcpm_psy, POWER_SUPPLY_PROP_ONLINE, online);
		if (rc)
			return rc;
	}
	if (*online == TCPM_PSY_FIXED_ONLINE || *online == TCPM_PSY_OFFLINE)
		return 0;
	return -EAGAIN;
}

static int smb_finish_stop(struct tb371fc_smb1396 *chip,
			   struct power_supply *tcpm_psy)
{
	int online = -1;
	u8 mode = 0;
	int rc;

	rc = smb_confirm_switcher_off(chip, &mode);
	if (rc) {
		dev_err_ratelimited(&chip->client->dev,
				    "PPS stop (%s): switcher off unconfirmed, mode=0x%02x rc=%d\n",
				    chip->stop_reason, mode, rc);
		return rc;
	}

	rc = smb_confirm_fixed_pd(tcpm_psy, &online);
	if (rc) {
		dev_warn_ratelimited(&chip->client->dev,
				     "PPS stop (%s): fixed PD unconfirmed, TCPM online=%d rc=%d\n",
				     chip->stop_reason, online, rc);
		return rc;
	}

	dev_info(&chip->client->dev,
		 "PPS stop confirmed (%s): switcher off, mode=0x%02x, TCPM online=%d\n",
		 chip->stop_reason, mode, online);
	if (online == TCPM_PSY_OFFLINE)
		chip->pps_unsupported = false;
	chip->req_vbus_mv = 0;
	chip->req_ibus_ma = 0;
	chip->vbus_low_ticks = 0;

	if (chip->ws && chip->ws_held) {
		__pm_relax(chip->ws);
		chip->ws_held = false;
	}

	chip->state = chip->cooldown_ticks > 0 ? CP_COOLDOWN : CP_IDLE;
	if (chip->cp_psy)
		power_supply_changed(chip->cp_psy);
	return 0;
}

static int smb_stop_cp(struct tb371fc_smb1396 *chip,
		       struct power_supply *tcpm_psy,
		       const char *reason, int cooldown_ticks)
{
	if (chip->state != CP_STOPPING) {
		chip->state = CP_STOPPING;
		chip->stop_reason = reason;
		chip->cooldown_ticks = cooldown_ticks;
		if (chip->ws && !chip->ws_held) {
			__pm_stay_awake(chip->ws);
			chip->ws_held = true;
		}
	}

	return smb_finish_stop(chip, tcpm_psy);
}

static int smb_read_status(struct tb371fc_smb1396 *chip)
{
	int rc;

	rc = smb_read(chip, SMB1396_VIN_STATUS_REG, &chip->last_vin_sts);
	if (rc)
		return rc;
	rc = smb_read(chip, SMB1396_FAULT_STATUS_REG, &chip->last_fault_sts);
	if (rc)
		return rc;

	rc = smb_read(chip, SMB1396_MODE_STATUS_REG, &chip->last_mode_sts);
	if (rc)
		return rc;
	rc = smb_read(chip, SMB1396_WIN_STATUS_REG, &chip->last_win_sts);
	if (rc)
		return rc;
	return smb_read(chip, SMB1396_ILIM_STATUS_REG, &chip->last_ilim_sts);
}

static void smb_poll_work(struct work_struct *work)
{
	struct tb371fc_smb1396 *chip =
		container_of(work, struct tb371fc_smb1396, poll_work.work);
	struct power_supply *tcpm_psy = NULL;
	struct power_supply *bat_psy = NULL;
	struct power_supply *usb_psy = NULL;
	int tcpm_online = 0, usb_type = 0;
	int vbat_uv = 0, ibat_ua = 0, temp_dc = 250, vbus_uv = 0;
	int src_vmax_uv = 0, src_imax_ua = 0;
	int vbat_mv, ibat_ma, vbus_mv;
	int tgt_ibat, tgt_iin, vmax_mv, new_vbus;
	int rc;

	mutex_lock(&enable_lock);
	mutex_lock(&chip->lock);

	tcpm_psy = find_tcpm_psy();
	if (chip->state == CP_STOPPING) {
		smb_finish_stop(chip, tcpm_psy);
		goto out_resched;
	}

	rc = psy_get_int(tcpm_psy, POWER_SUPPLY_PROP_ONLINE, &tcpm_online);
	if (rc) {
		if (chip->state == CP_STARTING || chip->state == CP_ACTIVE)
			smb_stop_cp(chip, tcpm_psy, "tcpm_read_err", 10);
		goto out_resched;
	}

	bat_psy = power_supply_get_by_name("mm8013");
	usb_psy = power_supply_get_by_name("pm8150b-usb");

	/* Unplugged: reset pps_unsupported flag for next charger */
	if (tcpm_online == TCPM_PSY_OFFLINE) {
		chip->pps_unsupported = false;
		if (chip->state != CP_IDLE)
			smb_stop_cp(chip, tcpm_psy, "unplugged", 0);
		goto out_resched;
	}

	if (!enable) {
		chip->was_disabled = true;
		if (chip->state != CP_IDLE)
			smb_stop_cp(chip, tcpm_psy, "disabled_by_param", 0);
		goto out_resched;
	}

	if (chip->hw_state == SMB_HW_INIT_FAILED && chip->was_disabled)
		chip->hw_state = SMB_HW_UNINIT;
	chip->was_disabled = false;

	if (chip->hw_state == SMB_HW_UNINIT) {
		rc = smb_hw_init(chip);
		if (rc) {
			dev_err_ratelimited(&chip->client->dev,
					    "SMB1396 init failed (state=%d): %d\n",
					    chip->hw_state, rc);
			goto out_resched;
		}
	}
	if (chip->hw_state != SMB_HW_READY)
		goto out_resched;

	if ((chip->state == CP_STARTING || chip->state == CP_ACTIVE) &&
	    tcpm_online != TCPM_PSY_PPS_ONLINE) {
		smb_stop_cp(chip, tcpm_psy, "pps_contract_lost", 10);
		goto out_resched;
	}

	if (psy_get_int(bat_psy, POWER_SUPPLY_PROP_VOLTAGE_NOW, &vbat_uv) < 0 ||
	    psy_get_int(bat_psy, POWER_SUPPLY_PROP_CURRENT_NOW, &ibat_ua) < 0 ||
	    psy_get_int(bat_psy, POWER_SUPPLY_PROP_TEMP, &temp_dc) < 0) {
		if (chip->state != CP_IDLE)
			smb_stop_cp(chip, tcpm_psy, "fg_read_err", 10);
		goto out_resched;
	}
	rc = psy_get_int(usb_psy, POWER_SUPPLY_PROP_VOLTAGE_NOW, &vbus_uv);
	if (rc || vbus_uv <= 0) {
		dev_err_ratelimited(&chip->client->dev, "VBUS unavailable: %d uV rc=%d\n",
				    vbus_uv, rc);
		if (chip->state == CP_ACTIVE || chip->state == CP_STARTING)
			smb_stop_cp(chip, tcpm_psy, "vbus_read_err", 10);
		goto out_resched;
	}

	vbat_mv = vbat_uv / 1000;
	/* This board's MM8013 reports negative current into the battery. */
	ibat_ma = -(ibat_ua / 1000);
	vbus_mv = vbus_uv / 1000;
	chip->last_vbat_mv = vbat_mv;
	chip->last_ibat_ma = ibat_ma;
	chip->last_vbus_mv = vbus_mv;
	chip->last_temp_dc = temp_dc;

	if (chip->state == CP_COOLDOWN) {
		if (--chip->cooldown_ticks <= 0)
			chip->state = CP_IDLE;
		goto out_resched;
	}

	rc = smb_read_status(chip);
	if (rc) {
		if (chip->state != CP_IDLE)
			smb_stop_cp(chip, tcpm_psy, "smb1396_status_read_err", 10);
		goto out_resched;
	}

	if (chip->state == CP_IDLE) {
		if (chip->pps_unsupported)
			goto out_resched;
		rc = psy_get_int(tcpm_psy, POWER_SUPPLY_PROP_USB_TYPE, &usb_type);
		if (rc) {
			dev_err_ratelimited(&chip->client->dev, "USB type unavailable: %d\n", rc);
			goto out_resched;
		}
		if (usb_type != POWER_SUPPLY_USB_TYPE_PD &&
		    usb_type != POWER_SUPPLY_USB_TYPE_PD_PPS)
			goto out_resched;
		if (vbat_mv < SAFE_VBAT_MIN_MV || vbat_mv > SAFE_VBAT_ENTER_MAX_MV)
			goto out_resched;
		if (temp_dc < SAFE_TEMP_MIN_DECI_C || temp_dc > SAFE_TEMP_MAX_DECI_C)
			goto out_resched;

		/* Try activating PPS on TCPM */
		rc = psy_set_int(tcpm_psy, POWER_SUPPLY_PROP_ONLINE,
				 TCPM_PSY_PPS_ONLINE);
		if (rc == -EAGAIN || rc == -EBUSY) {
			/* TCPM still completing initial PD negotiation; retry next tick */
			goto out_resched;
		}
		if (rc < 0) {
			dev_info(&chip->client->dev,
				 "Source does not support PPS (rc=%d), staying on Fixed PD\n",
				 rc);
			chip->pps_unsupported = true;
			goto out_resched;
		}
		rc = psy_get_int(tcpm_psy, POWER_SUPPLY_PROP_VOLTAGE_MAX, &src_vmax_uv);
		if (!rc)
			rc = psy_get_int(tcpm_psy, POWER_SUPPLY_PROP_CURRENT_MAX, &src_imax_ua);
		if (rc || src_vmax_uv / 1000 < SAFE_VBUS_MIN_MV || src_imax_ua < 500000) {
			dev_err_ratelimited(&chip->client->dev,
					    "Invalid PPS limits: %d uV %d uA rc=%d\n",
					    src_vmax_uv, src_imax_ua, rc);
			smb_stop_cp(chip, tcpm_psy, "pps_limits_invalid", 20);
			goto out_resched;
		}
		vmax_mv = min(src_vmax_uv / 1000, SAFE_VBUS_MAX_MV);
		tgt_iin = min(clamp(max_iin_ma, 1000, 4000), src_imax_ua / 1000);

		/* Initial safe PPS voltage: 2 * VBAT + 400mV */
		new_vbus = clamp(2 * vbat_mv + 400, SAFE_VBUS_MIN_MV, vmax_mv);
		new_vbus = (new_vbus / PPS_STEP_MV) * PPS_STEP_MV;

		rc = psy_set_int(tcpm_psy, POWER_SUPPLY_PROP_CURRENT_NOW,
				 tgt_iin * 1000);
		if (!rc)
			rc = psy_set_int(tcpm_psy, POWER_SUPPLY_PROP_VOLTAGE_NOW,
					 new_vbus * 1000);
		if (!rc)
			rc = smb_set_iin_ma(chip, tgt_iin);
		if (rc) {
			dev_err(&chip->client->dev, "PPS setup %d mA %d mV failed: %d\n",
				tgt_iin, new_vbus, rc);
			smb_stop_cp(chip, tcpm_psy, "pps_setup_failed", 20);
			goto out_resched;
		}
		chip->req_vbus_mv = new_vbus;
		chip->req_ibus_ma = tgt_iin;
		chip->state = CP_STARTING;
		chip->log_ticks = 0;
		chip->vbus_low_ticks = 0;
		if (chip->ws && !chip->ws_held) {
			__pm_stay_awake(chip->ws);
			chip->ws_held = true;
		}

		dev_info(&chip->client->dev,
			 "PPS activated: src_max=%dmV/%dmA req=%dmV/%dmA vbat=%dmV temp=%d.%dC\n",
			 src_vmax_uv / 1000, src_imax_ua / 1000,
			 new_vbus, tgt_iin, vbat_mv,
			 temp_dc / 10, abs(temp_dc % 10));
		goto out_resched;
	}

	/* Safety checks for CP_STARTING / CP_ACTIVE */
	if (vbat_mv >= SAFE_VBAT_CUTOFF_MV) {
		smb_stop_cp(chip, tcpm_psy, "vbat_cutoff", 60);
		goto out_resched;
	}
	if (temp_dc >= SAFE_TEMP_CUTOFF_DECI_C || temp_dc < SAFE_TEMP_MIN_DECI_C) {
		smb_stop_cp(chip, tcpm_psy, "temp_out_of_range", 40);
		goto out_resched;
	}
	if (chip->last_fault_sts & (FAULT_TEMP_SHDWN | FAULT_CFLY_HARD_LATCH |
				    FAULT_DIV2_IREV_LATCH)) {
		smb_stop_cp(chip, tcpm_psy, "smb1396_hw_fault", 40);
		goto out_resched;
	}
	if (chip->last_vin_sts & USB_IN_OVLO) {
		smb_stop_cp(chip, tcpm_psy, "smb1396_vin_ovlo", 20);
		goto out_resched;
	}

	if (chip->state == CP_STARTING) {
		/* Verify VBUS settled in 2*VBAT window before enabling switcher */
		if (vbus_mv < 2 * vbat_mv - 100) {
			smb_stop_cp(chip, tcpm_psy, "vbus_not_ready", 20);
			goto out_resched;
		}
		rc = smb_set_switcher(chip, true);
		if (rc < 0) {
			smb_stop_cp(chip, tcpm_psy, "switcher_en_failed", 20);
			goto out_resched;
		}
		chip->state = CP_ACTIVE;
		dev_info(&chip->client->dev,
			 "SMB1396 2:1 switcher ENABLED: vbus=%dmV req=%dmV vbat=%dmV\n",
			 vbus_mv, chip->req_vbus_mv, vbat_mv);
		if (chip->cp_psy)
			power_supply_changed(chip->cp_psy);
		goto out_resched;
	}

	/* CP_ACTIVE closed-loop CC/CV regulation */
	/* Never treat discharge or zero net current as a request to raise VBUS. */
	if (ibat_ma <= 0) {
		smb_stop_cp(chip, tcpm_psy, "no_net_charge", 10);
		goto out_resched;
	}
	if (vbus_mv < 6000) {
		if (++chip->vbus_low_ticks >= 2) {
			smb_stop_cp(chip, tcpm_psy, "vbus_dropped_below_6v", 4);
			goto out_resched;
		}
	} else {
		chip->vbus_low_ticks = 0;
	}

	rc = psy_get_int(tcpm_psy, POWER_SUPPLY_PROP_VOLTAGE_MAX, &src_vmax_uv);
	if (rc || src_vmax_uv / 1000 < SAFE_VBUS_MIN_MV ||
	    chip->req_vbus_mv > src_vmax_uv / 1000) {
		dev_err_ratelimited(&chip->client->dev, "PPS voltage limit: %d uV rc=%d\n",
				    src_vmax_uv, rc);
		smb_stop_cp(chip, tcpm_psy, "pps_vmax_invalid", 10);
		goto out_resched;
	}
	vmax_mv = min(src_vmax_uv / 1000, SAFE_VBUS_MAX_MV);
	tgt_ibat = clamp(target_ibat_ma, 1500, 6000);

	/* CV taper near full battery */
	if (vbat_mv >= SAFE_VBAT_TAPER_MV) {
		if (ibat_ma < 1200) {
			smb_stop_cp(chip, tcpm_psy, "cv_taper_complete", 120);
			goto out_resched;
		}
		new_vbus = max(chip->req_vbus_mv - PPS_STEP_MV, SAFE_VBUS_MIN_MV);
	} else {
		new_vbus = chip->req_vbus_mv;
		if ((chip->last_win_sts & DIV2_WIN_OV) || ibat_ma > tgt_ibat + 150) {
			new_vbus -= PPS_STEP_MV * 2;
		} else if (chip->last_win_sts & DIV2_WIN_UV) {
			new_vbus += PPS_STEP_MV * 2;
		} else if (!(chip->last_ilim_sts & DIV2_IN_ILIM) &&
			   ibat_ma < tgt_ibat - 200) {
			int step = (tgt_ibat - ibat_ma > 1000) ?
				   (PPS_STEP_MV * 4) : PPS_STEP_MV;
			new_vbus += step;
		}
		new_vbus = clamp(new_vbus, SAFE_VBUS_MIN_MV, vmax_mv);
		new_vbus = (new_vbus / PPS_STEP_MV) * PPS_STEP_MV;
	}

	if (new_vbus != chip->req_vbus_mv) {
		rc = psy_set_int(tcpm_psy, POWER_SUPPLY_PROP_VOLTAGE_NOW,
				 new_vbus * 1000);
		if (rc) {
			dev_err(&chip->client->dev, "PPS request %d mV failed: %d\n",
				new_vbus, rc);
			smb_stop_cp(chip, tcpm_psy, "pps_tx_failed", 6);
			goto out_resched;
		}
		chip->req_vbus_mv = new_vbus;
	}

	if (++chip->log_ticks >= 4) {
		int pwr_mw = (vbat_mv * max(ibat_ma, 0)) / 1000;

		chip->log_ticks = 0;
		dev_info(&chip->client->dev,
			 "PPS active: req=%dmV vbus=%dmV vbat=%dmV ibat=%dmA (~%d.%dW) temp=%d.%dC sts=m:%02x/w:%02x/v:%02x/f:%02x/i:%02x\n",
			 chip->req_vbus_mv, vbus_mv, vbat_mv, ibat_ma,
			 pwr_mw / 1000, (pwr_mw % 1000) / 100,
			 temp_dc / 10, abs(temp_dc % 10),
			 chip->last_mode_sts, chip->last_win_sts,
			 chip->last_vin_sts, chip->last_fault_sts,
			 chip->last_ilim_sts);
	}

out_resched:
	if (usb_psy)
		power_supply_put(usb_psy);
	if (bat_psy)
		power_supply_put(bat_psy);
	if (tcpm_psy)
		power_supply_put(tcpm_psy);
	mutex_unlock(&chip->lock);
	mutex_unlock(&enable_lock);

	schedule_delayed_work(&chip->poll_work,
			      msecs_to_jiffies(chip->state == CP_ACTIVE ? 500 : 1000));
}

static void tb371fc_smb1396_remove(struct i2c_client *client)
{
	struct tb371fc_smb1396 *chip = i2c_get_clientdata(client);
	struct power_supply *tcpm_psy = find_tcpm_psy();
	int attempt, rc = 0;

	cancel_delayed_work_sync(&chip->poll_work);
	mutex_lock(&chip->lock);
	if (chip->hw_state != SMB_HW_UNINIT) {
		for (attempt = 0; attempt < 3; attempt++) {
			rc = smb_stop_cp(chip, tcpm_psy, "driver_teardown", 0);
			if (!rc)
				break;
			if (attempt < 2)
				msleep(20);
		}
		if (rc)
			dev_err(&client->dev, "PPS stop unconfirmed during teardown: %d\n", rc);
	}
	mutex_unlock(&chip->lock);
	if (tcpm_psy)
		power_supply_put(tcpm_psy);
	if (chip->ws) {
		wakeup_source_unregister(chip->ws);
		chip->ws = NULL;
	}
}

static struct tb371fc_smb1396 c;
static void reset(int r){
 memset(&c,0,sizeof c); c.state=CP_ACTIVE; c.hw_state=SMB_HW_READY; c.req_vbus_mv=8400;c.switcher_en=true;
 enable=true;raw=r;vbat=4000;temp=250;vbus=8400;contract=TCPM_PSY_PPS_ONLINE;sw=1;
 errprop=errset=errreg=-1;writes=last=reads=ilim=errdac=updates=0;limit=10000000;
 cancel_calls=msleep_calls=wup_unreg_calls=0;lock_held=0;enable_lock.held=0;
}
static void run(void){smb_poll_work(&c.poll_work.work);assert(!c.lock.held && !lock_held);}
static void stopped(void){assert(c.state==CP_COOLDOWN&&!sw&&!writes&&contract==TCPM_PSY_FIXED_ONLINE);}
int main(void){
 (void)i2c_bus;
 assert(enable==ORIG);
 reset(-6500000);run();
 printf("original=%d high current feedback=%d command_delta=%d\n",ORIG,c.last_ibat_ma,last-8400);
 if(ORIG){assert(last>8400);return 0;}
 assert(last<8400&&c.last_ibat_ma==6500);
 reset(-5800000);run();assert(!writes&&c.last_ibat_ma==5800);
 reset(-1000000);vbat=SAFE_VBAT_TAPER_MV;run();stopped();
 reset(-3000000);vbat=SAFE_VBAT_TAPER_MV;run();assert(sw&&last<8400);
 reset(800000);run();stopped();assert(c.last_ibat_ma==-800);
 reset(0);run();stopped();
 reset(-3000000);ilim=DIV2_IN_ILIM;run();assert(!writes);
 reset(-3000000);errprop=100+POWER_SUPPLY_PROP_CURRENT_NOW;run();stopped();
 reset(-3000000);errprop=200+POWER_SUPPLY_PROP_VOLTAGE_NOW;run();stopped();
 reset(-3000000);errreg=SMB1396_WIN_STATUS_REG;run();stopped();
 reset(-3000000);errreg=SMB1396_ILIM_STATUS_REG;run();stopped();
 reset(-3000000);temp=SAFE_TEMP_CUTOFF_DECI_C;run();stopped();
 reset(-3000000);limit=8100000;run();stopped();
 reset(-3000000);errset=POWER_SUPPLY_PROP_VOLTAGE_NOW;run();stopped();
 reset(-3000000);c.state=CP_IDLE;sw=0;contract=1;errset=POWER_SUPPLY_PROP_CURRENT_NOW;run();stopped();
 reset(-3000000);c.state=CP_STARTING;sw=0;vbus=0;run();stopped();
 reset(-3000000);c.state=CP_IDLE;sw=0;contract=1;errdac=-EIO;run();assert(!sw&&contract==1&&c.state==CP_COOLDOWN);

 /* v2: disabled idle never touches hardware */
 reset(-3000000);c.state=CP_IDLE;c.hw_state=SMB_HW_UNINIT;sw=0;contract=1;enable=false;reads=updates=0;
 run();assert(!writes&&!sw&&reads==0&&updates==0&&c.hw_state==SMB_HW_UNINIT);

 /* v2: disabled active path still runs safe stop confirmation */
 reset(-3000000);c.state=CP_ACTIVE;c.hw_state=SMB_HW_READY;sw=1;contract=TCPM_PSY_PPS_ONLINE;enable=false;
 run();assert(!sw&&contract==TCPM_PSY_FIXED_ONLINE&&c.state==CP_IDLE);

 /* v2: lazy init success through real wrapper */
 reset(-3000000);c.state=CP_IDLE;c.hw_state=SMB_HW_UNINIT;sw=0;contract=TCPM_PSY_FIXED_ONLINE;reads=updates=0;errdac=0;
 run();assert(c.hw_state==SMB_HW_READY&&reads>=3&&updates>=9&&!sw);

 /* v2: init failure marks INIT_FAILED, attempts rollback, does not start CP */
 reset(-3000000);c.state=CP_IDLE;c.hw_state=SMB_HW_UNINIT;sw=1;c.switcher_en=true;contract=TCPM_PSY_FIXED_ONLINE;errdac=-EIO;reads=updates=0;
 run();assert(c.hw_state==SMB_HW_INIT_FAILED&&!sw&&c.state==CP_IDLE&&reads>=5&&updates>=10);
 int fail_r=reads,fail_u=updates;
 /* v2: INIT_FAILED is latched while enable stays true (no poll-loop retry) */
 run();assert(c.hw_state==SMB_HW_INIT_FAILED&&reads==fail_r&&updates==fail_u);
 /* v2: a disabled poll re-arms one retry on next enable */
 enable=false;run();assert(c.hw_state==SMB_HW_INIT_FAILED&&reads==fail_r&&updates==fail_u);
 enable=true;run();assert(c.hw_state==SMB_HW_INIT_FAILED&&reads>fail_r&&updates>fail_u);
 fail_r=reads;fail_u=updates;
 run();assert(reads==fail_r&&updates==fail_u);

 /* v2: remove after INIT_FAILED still stops/confirms, cancel before lock */
 int r0=reads,u0=updates;
 tb371fc_smb1396_remove((struct i2c_client *)&c);
 assert(cancel_calls==1&&msleep_calls==0&&reads>r0&&updates>u0&&!c.lock.held);

 /* v2: remove after UNINIT skips all hardware access */
 reset(-3000000);c.state=CP_IDLE;c.hw_state=SMB_HW_UNINIT;sw=0;contract=TCPM_PSY_FIXED_ONLINE;reads=updates=0;
 tb371fc_smb1396_remove((struct i2c_client *)&c);
 assert(cancel_calls==1&&msleep_calls==0&&reads==0&&updates==0&&c.state==CP_IDLE);

 /* v2: rollback read failure still marks INIT_FAILED and teardown retries 3x */
 reset(-3000000);c.state=CP_IDLE;c.hw_state=SMB_HW_UNINIT;sw=1;c.switcher_en=true;errdac=-EIO;errreg=SMB1396_MISC_SL_SWITCH_EN_REG;reads=updates=0;
 int rc=smb_hw_init(&c);
 assert(rc==-EIO&&c.hw_state==SMB_HW_INIT_FAILED);
 r0=reads;u0=updates;
 tb371fc_smb1396_remove((struct i2c_client *)&c);
 assert(cancel_calls==1&&msleep_calls==2&&reads>r0&&updates>u0&&c.state==CP_STOPPING);

 puts("PASS 25 cases (incl v2 tri-state rollback/teardown/disabled); offline only");
}
