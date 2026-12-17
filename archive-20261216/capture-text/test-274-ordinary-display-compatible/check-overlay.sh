set -euo pipefail
cd /mnt/d/capture/test-274-ordinary-display-compatible
old=../test-270-ack-labelled-overlay/entry-2.dtbo
diff -u <(dtc -qs -I dtb -O dts "$old" | sed '/^\tcompatible =/d') <(dtc -qs -I dtb -O dts entry-2-padded.dtbo | sed '/^\tcompatible =/d')
fdtoverlay -i ../test-273-ack-android-ordinary-boot/ack-labelled.dtb -o merged.dtb entry-2-padded.dtbo
test "$(fdtget -ts merged.dtb /chosen tb371fc,dtbo-control)" = entry-2
