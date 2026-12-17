set -euo pipefail
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
out=/mnt/d/capture/test-258-ufs-bundle-autostart
tools="$repo/tools/ack-workflow"
bash -n "$tools/build-vendor-ram-layer.sh"
stock=/mnt/d/capture/test-219-ack-fbe-scratch-data/vendor-a-before.img
donor=/mnt/d/capture/test-228-ueventd-lights/vendor-228.img
unshare --mount --propagation private bash "$tools/build-vendor-ram-layer.sh" "$stock" "$donor" "$out" --native-misc --pdb-path-perms