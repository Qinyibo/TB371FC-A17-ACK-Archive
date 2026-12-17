set -euo pipefail
cd /mnt/d/capture/test-274-ordinary-display-compatible
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
dtc -q -I dts -O dtb -o rebuilt-274.dtbo "$repo/tools/ack-workflow/tb371fc-r108-ordinary-boot.dtso"
diff -u <(dtc -qs -I dtb -O dts entry-2.dtbo) <(dtc -qs -I dtb -O dts rebuilt-274.dtbo)
base=../test-273-ack-android-ordinary-boot/ack-labelled.dtb
fdtoverlay -i "$base" -o rebuilt-merged.dtb rebuilt-274.dtbo
test "$(fdtget -ts rebuilt-merged.dtb /chosen tb371fc,dtbo-control)" = entry-2
sha256sum rebuilt-274.dtbo
