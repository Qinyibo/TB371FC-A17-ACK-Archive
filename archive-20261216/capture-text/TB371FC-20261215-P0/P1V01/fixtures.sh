set -euo pipefail
cd "$VOBJ"
for rate in 60 120; do
 ffmpeg -nostdin -loglevel error -f lavfi -i testsrc2=size=3840x2160:rate=$rate -frames:v $((rate*2)) -an -c:v libx265 -x265-params "pools=6:frame-threads=3:bframes=2:keyint=$rate:min-keyint=$rate:open-gop=0:scenecut=0:log-level=error" -threads 8 -pix_fmt yuv420p -preset ultrafast -b:v 12M -maxrate 16M -bufsize 24M -tag:v hvc1 "$VCAP/u$rate.mp4"
 ffprobe -v error -select_streams v:0 -show_entries stream=width,height,nb_frames,has_b_frames,duration,avg_frame_rate,bit_rate,level -of csv "$VCAP/u$rate.mp4"
done
