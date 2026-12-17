set -eu
cat /proc/sys/kernel/random/boot_id
getprop sys.boot_completed
echo '=== kernel input devices ==='
cat /proc/bus/input/devices
echo '=== Android evdev capabilities ==='
getevent -lp
echo '=== PMIC interrupts ==='
grep -Ei 'pmic_arb|spmi[-_]gpio|pwrkey|resin|volume' /proc/interrupts
echo '=== PMIC driver and storm messages ==='
dmesg | grep -Ei 'spmi_pmic_arb|gpio.keys|pm8941|bad_chained_irq|nobody cared|irq .*disabled' | tail -n 65
