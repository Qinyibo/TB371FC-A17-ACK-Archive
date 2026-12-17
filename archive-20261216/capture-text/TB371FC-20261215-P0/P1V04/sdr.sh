set -euo pipefail
ffmpeg -nostdin -loglevel error -f lavfi -i testsrc2=size=3840x2160:rate=30 -frames:v 30 -an -vf format=yuv420p10le -c:v libx265 -preset ultrafast -threads 5 -profile:v main10 -x265-params 'pools=4:frame-threads=2:keyint=30:bframes=2:repeat-headers=1:hdr10=0:colorprim=bt709:transfer=bt709:colormatrix=bt709:range=limited:log-level=error' -tag:v hvc1 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv sdr.mp4
ffprobe -v error -show_entries stream=profile,codec_name,pix_fmt,width,height,color_range,color_space,color_transfer,color_primaries,nb_frames -of default=nw=1 sdr.mp4
ffprobe -v error -read_intervals '%+#1' -show_frames -show_entries frame=side_data_list -of compact sdr.mp4 | head -c 700
ffmpeg -nostdin -v error -threads 4 -i sdr.mp4 -pix_fmt p010le -f framehash -hash sha256 sdr.hash
