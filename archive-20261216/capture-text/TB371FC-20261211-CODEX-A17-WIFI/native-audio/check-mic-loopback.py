from pathlib import Path
import math
import struct
import sys
import wave

p = Path(sys.argv[1])
with wave.open(str(p), "rb") as f:
    assert f.getframerate() == 48000 and f.getnchannels() == 1 and f.getsampwidth() == 2
    count = f.getnframes()
    data = f.readframes(count)
    samples = struct.unpack(f"<{len(data) // 2}h", data)
window = 12000
def amplitude(segment, freq):
    c = s = 0.0
    for i, sample in enumerate(segment):
        angle = 2 * math.pi * freq * i / 48000
        c += sample * math.cos(angle)
        s += sample * math.sin(angle)
    return 2 * math.hypot(c, s) / len(segment)
hits = 0
for start in range(0, len(samples) - window + 1, window):
    seg = samples[start:start + window]
    target = amplitude(seg, 880)
    side = max(1, amplitude(seg, 800), amplitude(seg, 960))
    ratio = 20 * math.log10(max(target, 0.001) / side)
    if ratio > 15 and target > 2:
        print(f"tone_window_seconds={start/48000:.2f} tone_880={target:.2f} band_delta_db={ratio:.2f}")
        hits += 1
print(f"frames={len(samples)} rate=48000 tone_windows={hits}")
if hits < 2:
    raise SystemExit("880 Hz acoustic loopback was not confirmed")
