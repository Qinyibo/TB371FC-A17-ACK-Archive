"""One read-only snapshot over an already verified TLS transport. No reconnect or role writes."""
from pathlib import Path
import datetime as dt
import re
import shlex
import wireless_events as adb

QUERY = r"""
set -e
show() {
    printf '%s ' "$1"
    cat "$1"
}
show /proc/uptime
show /sys/class/backlight/panel0-backlight/bl_power
for p in /sys/class/typec/port0/{orientation,data_role,power_role,port_type,power_operation_mode,vconn_source}; do show "$p"; done
partner=/sys/class/typec/port0-partner
if [ -d "$partner" ]; then
    show "$partner/accessory_mode"
    show "$partner/supports_usb_power_delivery"
    if [ "$(cat "$partner/supports_usb_power_delivery")" = yes ]; then
        show "$partner/usb_power_delivery_revision"
    fi
else
    printf 'partner absent\n'
fi
printf 'typec entries\n'
ls -1 /sys/class/typec
printf 'typec alternate modes\n'
ls -1 /sys/bus/typec/devices
for mode in /sys/bus/typec/devices/port0.* /sys/bus/typec/devices/port0-partner.* /sys/bus/typec/devices/port0-plug*.*; do
    if [ -d "$mode" ]; then
        for p in "$mode"/{svid,mode,active,vdo,displayport/configuration,displayport/pin_assignment,displayport/hpd,displayport/irq_hpd}; do
            if [ -f "$p" ]; then show "$p"; fi
        done
    fi
done
printf 'usb role entries\n'
ls -1 /sys/class/usb_role
for p in /sys/class/usb_role/*/role; do
    if [ -f "$p" ]; then show "$p"; fi
done
if [ -d /sys/class/udc/a600000.usb ]; then
    for p in /sys/class/udc/a600000.usb/{state,current_speed,maximum_speed}; do show "$p"; done
else
    printf 'a600000.usb UDC absent\n'
fi
show /config/usb_gadget/g1/UDC
readlink /sys/bus/i2c/devices/9-0028/driver
for node in /sys/firmware/devicetree/base/soc@0/{geniqup@8c0000/i2c@894000,display-subsystem@ae00000/displayport-controller@ae90000}/status; do
    printf '%s ' "$node"
    tr '\000' '\n' < "$node"
done
if [ -L /sys/bus/i2c/devices/19-0042/driver ]; then
    readlink /sys/bus/i2c/devices/19-0042/driver
elif [ -d /sys/bus/i2c/devices/19-0042 ]; then
    printf 'I2C19 address 42 unbound\n'
else
    printf 'I2C19 address 42 not enumerated\n'
fi
for d in /sys/class/regulator/regulator.*; do
    name=$(cat "$d/name")
    if [ "$name" = usb_vbus ]; then
        show "$d/state"
        show "$d/num_users"
        show "$d/microamps"
    fi
done
for p in /sys/class/power_supply/{mm8013/capacity,mm8013/temp,mm8013/current_now,mm8013/voltage_now,pm8150b-usb-observed/online,smb1396-cp/online,tcpm-source-psy-*/online,tcpm-source-psy-*/usb_type,tcpm-source-psy-*/voltage_now,tcpm-source-psy-*/current_now}; do show "$p"; done
for c in /sys/class/drm/card*-*; do
    if [ -f "$c/status" ]; then
        show "$c/status"
        show "$c/enabled"
        case "$c" in
            *-DP-*|*-HDMI-*)
                show "$c/modes"
                printf 'EDID bytes '
                wc -c < "$c/edid"
                ;;
        esac
    fi
done
show /proc/uptime
"""

def one():
    transports=adb.devices()
    endpoint=adb.endpoints(adb.call('mdns','services'))
    if not endpoint:
        raise RuntimeError("No paired TLS endpoint advertised")
    guid,addr=endpoint
    link=next((s for s in transports if s==addr or s.split('.')[0]==guid),None)
    if not link:
        raise RuntimeError("Paired TLS transport not connected")
    cable=adb.identity(adb.SERIAL) if adb.SERIAL in transports else None
    identity=adb.verify(link,cable)
    begin=dt.datetime.now(dt.timezone.utc)
    text=adb.call('-s',link,'shell','su 0 sh -c '+shlex.quote(QUERY),timeout=12)
    if adb.identity(link)!=identity:
        raise RuntimeError("Android session changed while collecting")
    out=Path(__file__).parent/'typec'
    out.mkdir(exist_ok=True)
    name=out/(begin.strftime('%Y%m%dT%H%M%S_%fZ')+'.txt')
    with name.open('x',encoding='utf8',newline='\n') as f:
        print('TLS verified; simultaneous wired transport:',cable is not None,file=f)
        print(text,file=f)
    print(name.name)
    print('\n'.join(s for s in text.splitlines() if re.search(r'(orientation|power_operation_mode|supports_usb_power_delivery|/state |current_speed|/status |partner absent|/active |/hpd |EDID bytes)',s)))
if __name__=='__main__':
    one()
