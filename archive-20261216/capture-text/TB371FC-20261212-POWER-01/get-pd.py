from gate2 import root,battery,run
p=root/'tcpm-01'
p.mkdir()
for f,c in [('tcpm','cat /sys/kernel/debug/usb/tcpm-*/log'),('kernel',"""dmesg | grep -iE 'pmic-typec|tcpm|pdphy|pm8150b|smb1396|healthd: battery|tb371fc smb5|usb disconnect|usb_pd'"""),('state','''cat /proc/uptime /sys/class/typec/port0/{power_role,power_operation_mode,orientation} /sys/class/power_supply/*/uevent
cat /proc/modules | grep -E 'tcpm|smb1396|mm8013'
for m in qcom_pmic_tcpm tcpm tb371fc_smb1396_pps mm8013; do echo "$m";od -An -tx1 /sys/module/$m/notes/.note.gnu.build-id;done
cat /proc/interrupts |grep -iE 'pmic|typec|pd-'
ls /sys/firmware/devicetree/base/soc@0/spmi@c440000/pmic@2/typec@1500/
''')]:
    battery('device')
    (p/(f+'.txt')).write_text(run('shell',c,timeout=30)+'\n',encoding='utf8')
