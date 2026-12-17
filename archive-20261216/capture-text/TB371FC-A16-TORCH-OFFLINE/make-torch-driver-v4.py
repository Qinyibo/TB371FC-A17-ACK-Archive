from pathlib import Path
import difflib, sys
d=Path(sys.argv[1]); original=Path(sys.argv[2]).read_text()
s=(d/"leds-qcom-flash-v3.c").read_text()
a=s.index("static int qcom_flash_force_torch_off(")
s=s[:a]+"""static int qcom_flash_check_torch_command(struct qcom_flash_led *led, bool on)
{
	struct qcom_flash_data *data = led->flash_data;
	u32 channels, module, mask = 0;
	int i, rc;

	for (i = 0; i < led->chan_count; i++)
		mask |= BIT(led->chan_id[i]);

	mutex_lock(&data->lock);
	rc = regmap_field_read(data->r_fields[REG_CHAN_EN], &channels);
	if (rc)
		goto out;

	/* Other channels may legitimately keep the common module enabled. */
	if (!on && (channels & mask)) {
		rc = -EIO;
		goto out;
	}
	if (!on && channels)
		goto out;

	rc = regmap_field_read(data->r_fields[REG_MODULE_EN], &module);
	if (rc)
		goto out;
	if (on ? ((channels & mask) != mask || !module) : module)
		rc = -EIO;
out:
	mutex_unlock(&data->lock);
	return rc;
}

"""+s[a:]
old="""	module_rc = set_flash_module_en(led, false);
	if (rc || module_rc) {"""
new="""	module_rc = set_flash_module_en(led, false);
	if (!rc && !module_rc)
		rc = qcom_flash_check_torch_command(led, false);
	if (rc || module_rc) {"""
assert s.count(old)==1
s=s.replace(old,new)
old="""	rc = set_flash_strobe(led, SW_STROBE, true);
	if (!rc)
		return 0;"""
new="""	rc = set_flash_strobe(led, SW_STROBE, true);
	if (!rc)
		rc = qcom_flash_check_torch_command(led, true);
	if (!rc)
		return 0;"""
assert s.count(old)==1
s=s.replace(old,new)
rel="drivers/leds/flash/leds-qcom-flash.c"
(d/"torch-qcom-review-v4-standalone.patch").write_text("".join(difflib.unified_diff(original.splitlines(True),s.splitlines(True),"a/"+rel,"b/"+rel)))
(d/"leds-qcom-flash-v4.c").write_text(s)
