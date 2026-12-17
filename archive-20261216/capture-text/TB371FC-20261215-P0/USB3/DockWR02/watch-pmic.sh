#!/system/bin/sh
# One private capture; no PD, regulator, display or IRQ-controller writes.
set -eu
set -o pipefail
cd /sys/kernel/tracing
test "$(getprop ro.serialno)" = TB371FC-UNIT-A
test "$(getprop ro.product.board)" = spinel
case "$1" in 3|30|90|180) duration=$1;; *) exit 64;; esac
group="tb37_$$"
sub="instances/$group"
made=''
cleanup() {
    rc=$?
    trap - EXIT
    set +e
    echo 0 > "$sub/tracing_on"
    if ! rmdir "$sub";then rc=71;fi
    for e in $made;do
        if ! echo "-:$group/$e" >>kprobe_events;then rc=72;fi
    done
    echo "STOP $group rc=$rc"
    exit "$rc"
}
irq_filter=$(awk '
 /pmic_arb/ && /(pm8941_pwrkey|cc-state-change|attach-detach|vbus-change)$/ {
    sub(/:$/,"",$1);printf "%sirq == %d",n?" || ":"",$1;n++
 }
 END { if (n!=4) exit 65 }
' /proc/interrupts)
test ! -e "events/$group"
mkdir "$sub"
trap cleanup EXIT
trap 'exit 69' HUP INT TERM
echo 0 > "$sub/tracing_on"
echo 96 > "$sub/buffer_size_kb"
echo boot > "$sub/trace_clock"
echo "$irq_filter" > "$sub/events/irq/irq_handler_entry/filter"
echo 1 > "$sub/events/irq/irq_handler_entry/enable"
probe() {
    echo "p:$group/$1 $2" >> kprobe_events
    made="$1 $made"
    echo 1 > "$sub/events/$group/$1/enable"
}
probe parent pmic_arb_chained_irq
probe dispatch periph_interrupt
probe key pm8941_pwrkey_irq
probe typec qcom_pmic_tcpm:pmic_typec_port_isr
probe cc tcpm:tcpm_cc_change
probe vbus tcpm:tcpm_vbus_change
probe dp_remove typec_displayport:dp_altmode_remove
probe hpd drm_connector_oob_hotplug_event
probe restart kernel_restart
echo 1 > "$sub/tracing_on"
echo "READY $group $irq_filter"
cat /proc/uptime
res=0
timeout "$duration" cat "$sub/trace_pipe" || res=$?
case "$res" in 124) :;; *) echo "Trace interrupted $res";exit 70;; esac
grep -hE 'overrun|dropped events' "$sub"/per_cpu/cpu*/stats |sort |uniq -c
cat /proc/uptime
