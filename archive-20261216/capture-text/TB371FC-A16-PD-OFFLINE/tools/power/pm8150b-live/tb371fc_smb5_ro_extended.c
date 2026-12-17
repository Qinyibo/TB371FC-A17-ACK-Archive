// SPDX-License-Identifier: GPL-2.0-only
/* One-shot, read-only SMB5 snapshot for native TB371FC; not a PD controller. */
#include <linux/bits.h>
#include <linux/device.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/of_platform.h>
#include <linux/platform_device.h>
#include <linux/spmi.h>

#define SMB5_PERPH_TYPE		0x1004
#define SMB5_CHGR_TYPE		0x02
#define SMB5_FCC_CFG		0x1061
#define SMB5_FV_CFG		0x1070
#define SMB5_AICL_ICL		0x1108
#define SMB5_AICL_STATUS	0x110a
#define SMB5_POWER_PATH		0x110b
#define SMB5_APSD_STATUS	0x1307
#define SMB5_APSD_RESULT	0x1308
#define SMB5_USB_RT_STATUS	0x1310
#define SMB5_USB_ICL_CFG	0x1370

static const u16 offsets[] = {
	SMB5_PERPH_TYPE, 0x1006, 0x1007, 0x100b, 0x1010, 0x1042,
	SMB5_FCC_CFG, SMB5_FV_CFG, 0x1208, 0x1306, SMB5_APSD_STATUS,
	SMB5_APSD_RESULT, SMB5_USB_RT_STATUS, 0x1340, SMB5_USB_ICL_CFG,
	0x1506, 0x1508, 0x1610, 0x100d, 0x1090, SMB5_AICL_ICL,
	SMB5_AICL_STATUS, SMB5_POWER_PATH, 0x1380,
};

static int read8(struct spmi_device *pm, u16 reg, u8 *val)
{
	int ret = spmi_ext_register_readl(pm, reg, val, 1);

	pr_info("TB371FC_SMB5_RO reg=%04x val=%02x rc=%d\n", reg, *val, ret);
	return ret;
}

static int __init get_smb5(void)
{
	struct device_node *node;
	struct platform_device *pdev;
	struct device *dev;
	struct spmi_device *pm;
	u8 plugin0 = 0, path0 = 0, plugin = 0, path = 0, kind = 0;
	u8 icl = 0, aicl = 0, fcc = 0, fv = 0, apsd = 0, result = 0, flags = 0;
	int i, ret;

	if (!of_machine_is_compatible("lenovo,tb371fc"))
		return -ENODEV;
	node = of_find_node_by_path("/soc@0/spmi@c440000");
	if (!node)
		return -ENODEV;
	pdev = of_find_device_by_node(node);
	of_node_put(node);
	if (!pdev)
		return -ENODEV;
	dev = device_find_child_by_name(&pdev->dev, "spmi-0");
	put_device(&pdev->dev);
	if (!dev)
		return -ENODEV;
	pm = spmi_device_alloc(to_spmi_controller(dev));
	if (IS_ERR(pm)) {
		ret = PTR_ERR(pm);
		goto put_ctrl;
	}
	pm->usid = 2;
	ret = read8(pm, SMB5_PERPH_TYPE, &kind);
	if (ret)
		goto put_pm;
	if (kind != SMB5_CHGR_TYPE) {
		ret = -ENODEV;
		goto put_pm;
	}
	ret = read8(pm, SMB5_USB_RT_STATUS, &plugin0);
	if (ret)
		goto put_pm;
	ret = read8(pm, SMB5_POWER_PATH, &path0);
	if (ret)
		goto put_pm;

	for (i = 1; i < ARRAY_SIZE(offsets); i++) {
		u8 v = 0;

		ret = read8(pm, offsets[i], &v);
		if (ret)
			goto put_pm;
		switch (offsets[i]) {
		case SMB5_FCC_CFG: fcc = v; break;
		case SMB5_FV_CFG: fv = v; break;
		case SMB5_APSD_STATUS: apsd = v; break;
		case SMB5_APSD_RESULT: result = v; break;
		case SMB5_USB_RT_STATUS: plugin = v; break;
		case SMB5_USB_ICL_CFG: icl = v; break;
		case SMB5_AICL_ICL: aicl = v; break;
		case SMB5_AICL_STATUS: flags = v; break;
		case SMB5_POWER_PATH: path = v; break;
		}
	}
	if (((plugin ^ plugin0) & BIT(4)) ||
	    ((path ^ path0) & (BIT(6) | BIT(4) | BIT(0)))) {
		ret = -EAGAIN;
		goto put_pm;
	}
	pr_info("TB371FC_CHARGE_SNAPSHOT usb_present=%u usb_selected_valid=%u apsd_valid=%u apsd=0x%02x icl_cfg_ua=%u aicl_ua=%u aicl_flags=0x%02x fcc_cfg_ua=%u fv_cfg_uv=%u\n",
		!!(plugin & BIT(4)),
		(path & (BIT(6) | BIT(4) | BIT(0))) == (BIT(4) | BIT(0)),
		!!(apsd & BIT(4)), result, icl * 50000, aicl * 50000,
		flags, fcc * 50000, 3600000 + fv * 10000);
put_pm:
	spmi_device_put(pm);
put_ctrl:
	put_device(dev);
	return ret;
}

static void __exit done(void) {}
module_init(get_smb5);
module_exit(done);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("TB371FC one-shot immutable charger snapshot");
