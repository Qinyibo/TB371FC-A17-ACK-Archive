set -euo pipefail
for f in before1080 before4k after1080 after4k; do
 ffmpeg -nostdin -v error -xerror -i "$f.mp4" -map 0:v:0 -c:v copy -bsf:v h264_mp4toannexb -f h264 - | sha256sum > "$f.avc.sha256"
 ffmpeg -nostdin -v error -xerror -threads 4 -i "$f.mp4" -map 0:v:0 -pix_fmt yuv420p -f framehash -hash sha256 "$f.decoded.sha256"
done
for t in 1080 4k; do
 cmp "before$t.avc.sha256" "after$t.avc.sha256"
 cmp "before$t.decoded.sha256" "after$t.decoded.sha256"
 echo "$t matches"
done
