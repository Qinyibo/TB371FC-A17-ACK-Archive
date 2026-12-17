// SPDX-License-Identifier: GPL-2.0
#include <linux/module.h>
#include <linux/of.h>
#include "fixed-dtbo.h"
static bool armed;
module_param(armed,bool,0400);
static int overlay;
static int __init start(void)
{
 struct device_node *n;
 u32 lo=0,hi=0;
 int rc;
 if (!armed || !of_machine_is_compatible("lenovo,tb371fc"))
  return -EPERM;
 n=of_find_node_by_path("/soc@0/rsc@18200000/regulators-tb371fc-front/ldo2");
 if (!n)
  return -ENODEV;
 of_property_read_u32(n,"regulator-min-microvolt",&lo);
 of_property_read_u32(n,"regulator-max-microvolt",&hi);
 of_node_put(n);
 if (lo!=1100000 || hi!=1100000)
  return -EINVAL;
 rc=of_overlay_fdt_apply(fixed_dtbo,sizeof(fixed_dtbo),&overlay,NULL);
 pr_info("TB371FC_HI1339 supported LDO2 selector 1104000: rc=%d cookie=%d\n",rc,overlay);
 if (rc && overlay>0)
  of_overlay_remove(&overlay);
 return rc;
}
module_init(start);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("TB371FC front camera 1.1V nominal rail selector diagnostic");
