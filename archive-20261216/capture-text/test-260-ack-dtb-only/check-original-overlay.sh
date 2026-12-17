set -e
cd /mnt/d/capture/test-260-ack-dtb-only
fdtget -tx ack-0.dtb /soc@0/pinctrl@f100000 gpio-reserved-ranges
fdtget -tx ack-0.dtb /soc@0/pinctrl@f100000 wakeup-parent
fdtget -tx stock-overlay-2.dtbo / qcom,board-id
printf 'fragments: '
fdtget -l stock-overlay-2.dtbo / | grep -c '^fragment@'
printf 'external fixups: '
fdtget -p stock-overlay-2.dtbo /__fixups__ | wc -l
printf 'absent from ACK symbols: '
fdtget -p stock-overlay-2.dtbo /__fixups__ > original-fixups.txt
fdtget -p ack-0.dtb /__symbols__ > ack-symbols.txt || test ! -s ack-symbols.txt
comm -23 <(LC_ALL=C sort original-fixups.txt) <(LC_ALL=C sort ack-symbols.txt) > absent-fixups.txt
wc -l < absent-fixups.txt
head -20 absent-fixups.txt
fdtoverlay -i stock-0.dtb -o stock-0-with-overlay-2.dtb stock-overlay-2.dtbo
if fdtoverlay -i ack-0.dtb -o ack-with-overlay-2.dtb stock-overlay-2.dtbo; then exit 3; fi