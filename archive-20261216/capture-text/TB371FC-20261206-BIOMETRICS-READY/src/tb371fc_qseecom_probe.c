// SPDX-License-Identifier: GPL-2.0
/*
 * Read-only TZ/QSEE app ID probe for TB371FC on ACK 6.18.65.
 * Calls qcom_scm_qseecom_app_get_id() without modifying TZ state or loading ELFs.
 */
#include <linux/module.h>
#include <linux/kernel.h>
#include <linux/firmware/qcom/qcom_scm.h>

static char *app_name = "";
module_param(app_name, charp, 0444);
MODULE_PARM_DESC(app_name, "Optional single TZ app name to query in addition to default probe list");

static const char *const default_apps[] = {
	"qcom.tz.uefisecapp",
	"goodixfp",
	"goodixfp64",
	"gf_ta",
	"keymaster64",
	"keymaster",
	"gatekeeper",
};

static void probe_one(const char *name)
{
	u32 app_id = 0;
	int rc;

	if (!name || !name[0])
		return;
	rc = qcom_scm_qseecom_app_get_id(name, &app_id);
	if (rc == 0)
		pr_info("tb371fc_qseecom_probe: FOUND app='%s' app_id=0x%08x\n", name, app_id);
	else
		pr_info("tb371fc_qseecom_probe: ABSENT app='%s' rc=%d\n", name, rc);
}

static int __init qsee_probe_init(void)
{
	int i;

	if (app_name && app_name[0]) {
		probe_one(app_name);
		return 0;
	}
	for (i = 0; i < ARRAY_SIZE(default_apps); i++)
		probe_one(default_apps[i]);
	return 0;
}

static void __exit qsee_probe_exit(void)
{
	pr_info("tb371fc_qseecom_probe: unloaded\n");
}

module_init(qsee_probe_init);
module_exit(qsee_probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("TB371FC read-only QSEECOM SCM app ID probe");
