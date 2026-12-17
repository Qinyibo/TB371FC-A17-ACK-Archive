set -e
d=/mnt/d/capture/test-241-smb5-board-audit
f="$d/stock-twrp-live.dtb"
g=/soc/qcom,spmi@c440000/qcom,pm8150b@2
p="$g/qcom,qpnp-smb5"
{
    echo "PM8150B path=$g"
    fdtget -t s "$f" "$g" compatible
    fdtget -t x "$f" "$g" reg
    echo "charger path=$p"
    for k in compatible status io-channel-names; do printf '%s=' "$k"; fdtget -t s "$f" "$p" "$k"; done
    for k in qcom,thermal-mitigation qcom,charger-temp-max qcom,smb-temp-max qcom,chg-term-src qcom,sec-charger-config qcom,auto-recharge-vbat-mv io-channels qcom,battery-data qcom,wd-bark-time-secs qcom,pd-thermal-mitigation qcom,chg-control-gpio lenovo,jeita_enable qcom,fv-max-uv qcom,fcc-max-ua qcom,max-voltage-uv qcom,fastchg-current-ma qcom,jeita-fcc-ranges qcom,jeita-fv-ranges qcom,otg-cl-ua qcom,hvdcp2-max-icl-ua; do
        printf '%s=' "$k"; fdtget -t x "$f" "$p" "$k" || :
    done
    for n in $(fdtget -l "$f" "$p"); do
        echo "charger subnode $n"
        for k in reg interrupts interrupt-parent; do printf '%s=' "$k"; fdtget -tx -d none "$f" "$p/$n" "$k"; done
        printf 'interrupt-names='; fdtget -ts -d none "$f" "$p/$n" interrupt-names
    done
} > "$d/stock-smb5-node.txt"
cat "$d/stock-smb5-node.txt"
