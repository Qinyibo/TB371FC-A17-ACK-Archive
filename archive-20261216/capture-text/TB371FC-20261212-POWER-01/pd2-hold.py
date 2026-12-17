from gate2 import run,battery,root
battery('device')
s=run('shell',"""set -eu
cd /sys/module/tb371fc_smb1396_pps/parameters
cat /proc/sys/kernel/random/boot_id
test "$(cat /proc/sys/kernel/random/boot_id)" = 972daa50-0ca9-4d2f-b11f-a7a27229ba01
test "$(cat /sys/class/power_supply/smb1396-cp/online)" = 0
test "$(cat /sys/class/typec/port0/power_operation_mode)" = default
cat enable
echo N > enable
cat enable
test "$(cat enable)" = N
cat /sys/class/power_supply/smb1396-cp/online /sys/class/power_supply/mm8013/{capacity,status,voltage_now,current_now,temp}""")
print(s)
(root/'pd2'/'pps-hold.txt').write_text(s,encoding='utf8')

