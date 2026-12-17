# Keep the USB link alive for Android's system and vendor reads.
attach_nbd()
{
    local index=$1 port=$2 size=$3 digest=$4
    local major minor node attempt sectors sample
    node=/dev/nbd$index
    IFS=: read -r major minor < "/sys/class/block/nbd$index/dev" ||
        abort_transfer "missing nbd$index"
    "$bb" mknod -m 0600 "$node" b "$major" "$minor" ||
        abort_transfer "cannot create nbd$index"
    /bin/tb371fc-nbd-attach "$node" "$port" "$size" 2>/dev/kmsg &
    local attach_pid=$!
    for attempt in 1 2 3 4 5 6 7 8 9 10; do
        read -r sectors < "/sys/class/block/nbd$index/size" || sectors=0
        [ "$sectors" = "$((size / 512))" ] && break
        kill -0 "$attach_pid" || abort_transfer "nbd$index client exited"
        "$bb" sleep 1
    done
    [ "$sectors" = "$((size / 512))" ] || abort_transfer "nbd$index not ready"
    read -r readonly < "/sys/class/block/nbd$index/ro"
    [ "$readonly" = 1 ] || abort_transfer "nbd$index is writable"
    sample=$( (set -o pipefail; "$bb" dd if="$node" bs=4096 count=1 2>/dev/kmsg |
        "$bb" sha256sum)) || abort_transfer "nbd$index sample read failed"
    [ "${sample%% *}" = "$digest" ] || abort_transfer "nbd$index sample hash mismatch"
    "$bb" losetup -r "/dev/loop$index" "$node" || abort_transfer "nbd$index loop setup failed"
    log "NBD read-only sample OK nbd$index bytes=$size"
}
