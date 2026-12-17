set -euo pipefail
d=/mnt/d/capture/test-263-start-kernel-marker
bash -n "$d/build-entry.sh"
for marker in 0 4; do
    bash "$d/build-entry.sh" "$marker" > "$d/build-$marker.log" 2>&1
    tail -10 "$d/build-$marker.log"
done