set -euo pipefail
cd /mnt/d/capture/test-270-ack-labelled-overlay
old=ack-labelled.dtb
fdtoverlay -i "$old" -o padded-test.dtb entry-2-padded.dtbo
fdtget -t s padded-test.dtb /chosen tb371fc,dtbo-control
fdtput -d padded-test.dtb /chosen tb371fc,dtbo-control
diff -u <(dtc -q -s -I dtb -O dts "$old") <(dtc -q -s -I dtb -O dts padded-test.dtb)
