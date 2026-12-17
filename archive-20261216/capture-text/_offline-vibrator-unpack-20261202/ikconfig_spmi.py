from pathlib import Path
cfg = Path(r"D:\capture\_offline-vibrator-unpack-20261202\ikconfig-test156").read_text(encoding="utf-8", errors="replace")
keys = (
    "SPMI", "MFD_SPMI", "PINCTRL_SPMI", "GPIO_SPMI", "QCOM_SPMI", "REGMAP_SPMI",
    "REGULATOR_FIXED", "REGULATOR_FIXED_VOLTAGE", "INPUT_FF", "INPUT=", "INPUT_MISC",
    "LEDS_CLASS", "LEDS_TRIGGER", "OF_SPMI", "MFD_QCOM"
)
for line in cfg.splitlines():
    if line.startswith("CONFIG_") or line.startswith("# CONFIG_"):
        if any(k in line for k in keys) or "SPMI" in line or "PINCTRL_QCOM" in line or "GPIO_MSM" in line:
            if any(x in line for x in ("SPMI", "PINCTRL", "REGULATOR_FIXED", "INPUT_FF", "INPUT=", "INPUT is", "LEDS_CLASS", "MFD_")):
                print(line)
