from pathlib import Path
import difflib, sys
p=Path(sys.argv[1]); out=Path(sys.argv[2]); old=p.read_text(); s=old
a=s.index("static int update_allowed_flash_current(")
b=s.index("static int set_flash_current(",a)
f=s[a:b]
def one(prior, new):
    global f
    assert f.count(prior)==1, prior
    f=f.replace(prior, new)
one("u32 therm_ma, avail_ma, thrsh[3], min_thrsh, sts;\n\tint rc = 0;",
    "u32 therm_ma, avail_ma, thrsh[3], min_thrsh, sts;\n\tu32 allowed_ma = 0;\n\tint rc = 0, restore_rc;")
one("rc = regmap_field_write(flash_data->r_fields[REG_THERM_THRSH1], min_thrsh);\n\tif (rc < 0)\n\t\tgoto unlock;",
    "rc = regmap_field_write(flash_data->r_fields[REG_THERM_THRSH1], min_thrsh);\n\tif (rc < 0)\n\t\tgoto restore;")
start=f.index("\t*current_ma = min_t(u32, *current_ma, avail_ma);")
end=f.index("\nunlock:",start)
f=f[:start]+"""	allowed_ma = min_t(u32, *current_ma, avail_ma);

restore:
	/* Try every restore, and never mask the first I/O error. */
	restore_rc = regmap_field_write(flash_data->r_fields[REG_THERM_THRSH1], thrsh[0]);
	if (!rc)
		rc = restore_rc;
	restore_rc = regmap_field_write(flash_data->r_fields[REG_THERM_THRSH2], thrsh[1]);
	if (!rc)
		rc = restore_rc;
	if (flash_data->hw_type == QCOM_MVFLASH_3CH) {
		restore_rc = regmap_field_write(flash_data->r_fields[REG_THERM_THRSH3], thrsh[2]);
		if (!rc)
			rc = restore_rc;
	}
	if (rc)
		goto unlock;

	/* Commit the new allowance only after the thermal checks and restores. */
	*current_ma = allowed_ma;
	led->current_in_use_ma = allowed_ma;
	flash_data->total_ma += allowed_ma;
	dev_dbg(led->flash.led_cdev.dev, "allowed flash current: %dmA, total current: %dmA\\n",
		allowed_ma, flash_data->total_ma);
"""+f[end:]
s=s[:a]+f+s[b:]
oldrel="""	while (flash_data->v4l2_flash[flash_data->leds_count] && flash_data->leds_count)
		v4l2_flash_release(flash_data->v4l2_flash[flash_data->leds_count--]);"""
newrel="""	while (flash_data->leds_count) {
		struct v4l2_flash *v4l2_flash = flash_data->v4l2_flash[--flash_data->leds_count];

		if (v4l2_flash)
			v4l2_flash_release(v4l2_flash);
	}"""
assert s.count(oldrel)==2
s=s.replace(oldrel,newrel)
oldprobe="""	return regmap_field_write(flash_data->r_fields[REG_TORCH_CLAMP], flash_data->torch_clamp);
release:"""
newprobe="""	rc = regmap_field_write(flash_data->r_fields[REG_TORCH_CLAMP], flash_data->torch_clamp);
	if (rc)
		goto release;
	return 0;
release:"""
assert s.count(oldprobe)==1
s=s.replace(oldprobe,newprobe)
rel="drivers/leds/flash/leds-qcom-flash.c"
(out/"torch-qcom-driver-review.patch").write_text("".join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),"a/"+rel,"b/"+rel)))
(out/p.name).write_text(s)
