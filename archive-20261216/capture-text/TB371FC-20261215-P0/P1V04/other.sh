set -euo pipefail
ffmpeg -nostdin -loglevel error -f lavfi -i testsrc2=size=3840x2160:rate=30 -frames:v 30 -an -vf format=yuv420p10le -c:v libx265 -preset ultrafast -threads 5 -profile:v main10 -x265-params 'pools=4:frame-threads=2:keyint=30:bframes=2:repeat-headers=1:hdr10=1:colorprim=bt2020:transfer=smpte2084:colormatrix=bt2020nc:range=limited:master-display=G(13250,34500)B(7500,3000)R(34000,16000)WP(15635,16450)L(6000000,100):max-cll=600,200:log-level=error' -tag:v hvc1 -color_primaries bt2020 -color_trc smpte2084 -colorspace bt2020nc -color_range tv other.mp4
ffprobe -v error -show_entries stream=profile,codec_name,pix_fmt,width,height,color_range,color_space,color_transfer,color_primaries,nb_frames -of default=nw=1 other.mp4
ffprobe -v error -read_intervals '%+#1' -show_frames -show_entries frame=side_data_list -of compact other.mp4 | head -c 700
ffmpeg -nostdin -v error -threads 4 -i other.mp4 -pix_fmt p010le -f framehash -hash sha256 other.hash
