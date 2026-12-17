from pathlib import Path
p = Path(r"<HOST-HOME>\Documents\Codex\2026-11-28\new-chat-4\work\offline\wt-review\research\hardware-vibrator\PATCHSET\tb371fc-pm8150b-haptics.dtsi")
t = p.read_text(encoding="utf-8")
old = """/* Fixed boost regulator. GPIO phandle must be SID2 pinctrl (pm8150b_gpios). */
vdd_hap_boost: regulator-haptics-boost {
	compatible = \"regulator-fixed\";
	regulator-name = \"vdd_hap_boost\";
	gpio = <&pm8150b_gpios 5 0>;
	pinctrl-names = \"default\";
	pinctrl-0 = <&haptics_boost_default>;
	startup-delay-us = <1000>;
	enable-active-high;
	status = \"okay\";
};
"""
new = """/* Fixed boost regulator. GPIO phandle must be SID2 pinctrl (pm8150b_gpios). */
/ {
	vdd_hap_boost: regulator-haptics-boost {
		compatible = \"regulator-fixed\";
		regulator-name = \"vdd_hap_boost\";
		gpio = <&pm8150b_gpios 5 0>;
		pinctrl-names = \"default\";
		pinctrl-0 = <&haptics_boost_default>;
		startup-delay-us = <1000>;
		enable-active-high;
		status = \"okay\";
	};
};
"""
if old not in t:
    raise SystemExit("pattern not found")
p.write_text(t.replace(old, new), encoding="utf-8", newline="\n")
print("replaced")
