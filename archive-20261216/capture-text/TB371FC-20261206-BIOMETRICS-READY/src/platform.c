// SPDX-License-Identifier: GPL-2.0
/*
 * Goodix fingerprint platform helpers ported to ACK 6.18.65 for TB371FC.
 * Fixes stock 4.19 bugs:
 *  - Uses devm_gpio_request_one cleanly (driver core releases on probe error/remove).
 *  - Eliminates duplicate regulator_get("vdd") vs goodix_vdd-supply.
 *  - Supports dry_run=1 mode for no-power/no-reset DT & GPIO probe test.
 */
#include <linux/delay.h>
#include <linux/workqueue.h>
#include <linux/of_gpio.h>
#include <linux/gpio.h>
#include <linux/regulator/consumer.h>
#include <linux/timer.h>
#include <linux/err.h>

#include "gf_spi.h"

#if defined(USE_SPI_BUS)
#include <linux/spi/spi.h>
#include <linux/spi/spidev.h>
#elif defined(USE_PLATFORM_BUS)
#include <linux/platform_device.h>
#endif

extern bool gf_dry_run;

static int gf_ensure_vdd_voltage(struct regulator *reg)
{
	int min_uV = 3104000, max_uV = 3304000;

	if (regulator_count_voltages(reg) > 0)
		return regulator_set_voltage(reg, min_uV, max_uV);
	return 0;
}

int gf_parse_dts(struct gf_dev *gf_dev)
{
	int rc = 0;
	struct device *dev = &gf_dev->spi->dev;
	struct device_node *np = dev->of_node;

	gf_dev->vdd_enabled = false;
	gf_dev->reset_gpio = -EINVAL;
	gf_dev->irq_gpio = -EINVAL;

	gf_dev->vdd_supply = devm_regulator_get_optional(dev, "goodix_vdd");
	if (IS_ERR(gf_dev->vdd_supply) && PTR_ERR(gf_dev->vdd_supply) == -ENODEV)
		gf_dev->vdd_supply = devm_regulator_get_optional(dev, "vdd");
	if (IS_ERR(gf_dev->vdd_supply)) {
		dev_err(dev, "goodix_fp: failed to get goodix_vdd/vdd regulator: %ld\n",
			PTR_ERR(gf_dev->vdd_supply));
		return PTR_ERR(gf_dev->vdd_supply);
	}

	if (!gf_dry_run) {
		rc = gf_ensure_vdd_voltage(gf_dev->vdd_supply);
		if (rc)
			dev_warn(dev, "goodix_fp: regulator_set_voltage returned %d (continuing)\n", rc);

		rc = regulator_enable(gf_dev->vdd_supply);
		if (rc) {
			dev_err(dev, "goodix_fp: failed to enable goodix_vdd: %d\n", rc);
			return rc;
		}
		gf_dev->vdd_enabled = true;
		dev_info(dev, "goodix_fp: goodix_vdd enabled (uV=%d)\n",
			 regulator_get_voltage(gf_dev->vdd_supply));
	} else {
		dev_info(dev, "goodix_fp: dry_run=1, skipping regulator_enable\n");
	}

	gf_dev->reset_gpio = of_get_named_gpio(np, "fp-gpio-reset", 0);
	if (gf_dev->reset_gpio < 0) {
		dev_err(dev, "goodix_fp: failed to get fp-gpio-reset: %d\n", gf_dev->reset_gpio);
		rc = gf_dev->reset_gpio;
		goto err_vdd;
	}

	rc = devm_gpio_request_one(dev, gf_dev->reset_gpio,
				     gf_dry_run ? GPIOF_IN : GPIOF_OUT_INIT_LOW,
				     "goodix_reset");
	if (rc) {
		dev_err(dev, "goodix_fp: failed to request reset gpio %d: %d\n", gf_dev->reset_gpio, rc);
		goto err_vdd;
	}

	gf_dev->irq_gpio = of_get_named_gpio(np, "fp-gpio-irq", 0);
	if (gf_dev->irq_gpio < 0) {
		dev_err(dev, "goodix_fp: failed to get fp-gpio-irq: %d\n", gf_dev->irq_gpio);
		rc = gf_dev->irq_gpio;
		goto err_vdd;
	}

	rc = devm_gpio_request_one(dev, gf_dev->irq_gpio, GPIOF_IN, "goodix_irq");
	if (rc) {
		dev_err(dev, "goodix_fp: failed to request irq gpio %d: %d\n", gf_dev->irq_gpio, rc);
		goto err_vdd;
	}

	dev_info(dev, "goodix_fp: parsed dts reset_gpio=%d irq_gpio=%d dry_run=%d\n",
		 gf_dev->reset_gpio, gf_dev->irq_gpio, gf_dry_run ? 1 : 0);
	return 0;

err_vdd:
	if (gf_dev->vdd_enabled && gf_dev->vdd_supply) {
		regulator_disable(gf_dev->vdd_supply);
		gf_dev->vdd_enabled = false;
	}
	return rc;
}

void gf_cleanup(struct gf_dev *gf_dev)
{
	struct device *dev = &gf_dev->spi->dev;

	dev_info(dev, "goodix_fp: cleanup\n");
	gf_dev->irq_gpio = -EINVAL;
	gf_dev->reset_gpio = -EINVAL;
	if (gf_dev->vdd_enabled && gf_dev->vdd_supply) {
		regulator_disable(gf_dev->vdd_supply);
		gf_dev->vdd_enabled = false;
	}
}

int gf_power_on(struct gf_dev *gf_dev)
{
	int rc = 0;

	if (gf_dry_run)
		return 0;
	if (gf_dev->vdd_supply && !gf_dev->vdd_enabled) {
		rc = regulator_enable(gf_dev->vdd_supply);
		if (rc)
			dev_err(&gf_dev->spi->dev, "goodix_fp: regulator_enable failed: %d\n", rc);
		else
			gf_dev->vdd_enabled = true;
	}
	msleep(10);
	return rc;
}

int gf_power_off(struct gf_dev *gf_dev)
{
	int rc = 0;

	if (gf_dry_run)
		return 0;
	if (gf_dev->vdd_supply && gf_dev->vdd_enabled) {
		rc = regulator_disable(gf_dev->vdd_supply);
		if (rc)
			dev_err(&gf_dev->spi->dev, "goodix_fp: regulator_disable failed: %d\n", rc);
		else
			gf_dev->vdd_enabled = false;
	}
	return rc;
}

int gf_hw_reset(struct gf_dev *gf_dev, unsigned int delay_ms)
{
	if (gf_dry_run)
		return 0;
	if (!gf_dev || !gpio_is_valid(gf_dev->reset_gpio)) {
		pr_err("goodix_fp: invalid reset_gpio\n");
		return -EINVAL;
	}
	gpio_direction_output(gf_dev->reset_gpio, 1);
	gpio_set_value(gf_dev->reset_gpio, 0);
	msleep(3);
	gpio_set_value(gf_dev->reset_gpio, 1);
	msleep(delay_ms);
	return 0;
}

int gf_irq_num(struct gf_dev *gf_dev)
{
	if (gf_dev && gpio_is_valid(gf_dev->irq_gpio))
		return gpio_to_irq(gf_dev->irq_gpio);
	return -EINVAL;
}
