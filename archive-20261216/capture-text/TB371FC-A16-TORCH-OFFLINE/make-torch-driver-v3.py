from pathlib import Path
import difflib, sys
out=Path(sys.argv[1]); p=out/"leds-qcom-flash.c"; src=p.read_text()
s=src
def one(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new)
one("\tu8\t\t\ttorch_clamp;\n};","\tu8\t\t\ttorch_clamp;\n\tbool\t\t\ttorch_fault_latched;\n};")
one("\tint rc = 0, restore_rc;\n\n\tmutex_lock(&flash_data->lock);","\tint rc = 0, restore_rc;\n\tbool restore_failed = false;\n\n\tmutex_lock(&flash_data->lock);\n\tif (strobe && flash_data->torch_fault_latched) {\n\t\trc = -EIO;\n\t\tgoto unlock;\n\t}")
for idx in range(3):
    tab="\t" if idx<2 else "\t\t"
    old=f"{tab}restore_rc = regmap_field_write(flash_data->r_fields[REG_THERM_THRSH{idx+1}], thrsh[{idx}]);\n{tab}if (!rc)"
    one(old,old.replace(f"\n{tab}if (!rc)",f"\n{tab}restore_failed |= !!restore_rc;\n{tab}if (!rc)"))
one("\tif (rc)\n\t\tgoto unlock;\n\n\t/* Commit the new allowance", "\tif (restore_failed)\n\t\tflash_data->torch_fault_latched = true;\n\tif (rc)\n\t\tgoto unlock;\n\n\t/* Commit the new allowance")
a=s.index("static int qcom_flash_led_brightness_set(")
b=s.index("static const struct led_flash_ops",a)
s=s[:a]+"""/*
 * A failed bus operation does not prove the write did not take effect.
 * Attempt both independent off paths, even if the first fails.
 */
static int qcom_flash_force_torch_off(struct qcom_flash_led *led)
{
	struct qcom_flash_data *data = led->flash_data;
	u32 current_ma = 0;
	int rc, module_rc;

	rc = set_flash_strobe(led, SW_STROBE, false);
	module_rc = set_flash_module_en(led, false);
	if (rc || module_rc) {
		mutex_lock(&data->lock);
		data->torch_fault_latched = true;
		mutex_unlock(&data->lock);
		return rc ? rc : module_rc;
	}
	update_allowed_flash_current(led, &current_ma, false);
	return 0;
}

static int qcom_flash_led_brightness_set(struct led_classdev *led_cdev,
					enum led_brightness brightness)
{
	struct led_classdev_flash *fled_cdev = lcdev_to_flcdev(led_cdev);
	struct qcom_flash_led *led = flcdev_to_qcom_fled(fled_cdev);
	u32 current_ma = brightness * led->max_torch_current_ma / LED_FULL;
	int rc;

	rc = qcom_flash_force_torch_off(led);
	if (rc || !brightness)
		return rc;

	rc = update_allowed_flash_current(led, &current_ma, true);
	if (rc)
		return rc;
	if (!current_ma)
		return -EBUSY;

	rc = set_flash_current(led, current_ma, TORCH_MODE);
	if (rc)
		goto fail_off;

	/* The board-specific successor must bound torch runtime. */
	rc = set_flash_timeout(led, 0);
	if (rc)
		goto fail_off;

	rc = set_flash_module_en(led, true);
	if (rc)
		goto fail_off;

	rc = set_flash_strobe(led, SW_STROBE, true);
	if (!rc)
		return 0;

fail_off:
	qcom_flash_force_torch_off(led);
	return rc;
}

"""+s[b:]
rel="drivers/leds/flash/leds-qcom-flash.c"
(out/"torch-qcom-driver-safety-v3.patch").write_text("".join(difflib.unified_diff(src.splitlines(True),s.splitlines(True),"a/"+rel,"b/"+rel)))
(out/"leds-qcom-flash-v3.c").write_text(s)
