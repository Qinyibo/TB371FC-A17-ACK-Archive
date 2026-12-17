"""Offline only. Read an extracted TB371FC vendor tree and prior text evidence."""
from pathlib import Path
import sys
import struct
import hashlib
import xml.etree.ElementTree as ET
import zlib

vendor = Path(sys.argv[1])
root = Path(__file__).resolve().parent
etc = vendor / "etc"
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def xml(path):
    return ET.parse(etc / path).getroot()

for f in ("apex/com.android.hardware.audio.apex", "lib/modules/snd-soc-tfa98xx.ko",
          "firmware/tfa98xx_QS.cnt", "etc/audio_effects_config.xml"):
    print(f, digest(vendor / f))

policy = xml("audio_policy_configuration.xml")
includes = [e.get("href") for e in policy.iter() if e.tag.endswith("include")]
assert {"audio_policy_volumes.xml", "default_volume_tables.xml"} <= set(includes)
speakers = [e for e in xml("audio_policy_volumes.xml").iter("volume")
            if e.get("deviceCategory") == "DEVICE_CATEGORY_SPEAKER"]
music, = [e for e in speakers if e.get("stream") == "AUDIO_STREAM_MUSIC"]
ref = music.attrib["ref"]
table, = [e for e in xml("default_volume_tables.xml").iter("reference") if e.get("name") == ref]
print("Speaker MUSIC", ref, [p.text for p in table.iter("point")])
print("Same named reference used by", [e.get("stream") for e in speakers if e.get("ref") == ref])
for f in ("audio_effects.xml", "audio_effects_config.xml"):
    effects = xml(f)
    print(f, "DAP", [e.get("name") for e in effects.iter() if e.get("library") == "dap"],
          "postprocessing sections", sum(e.tag.split("}")[-1] in ("postprocess","deviceEffects") for e in effects.iter()))
for t in xml("dolby/dax-default.xml").iter("tuning"):
    if t.get("endpoint_type") == "speaker":
        print(t.get("name"), t.get("tuned_rate"), "channels", t.get("output_channels"),
              "regulator", t.find(".//regulator-enable").get("value"),
              "speaker-dist", t.find(".//regulator-speaker-dist-enable").get("value"),
              "bands", len(t.findall(".//band_regulator")))

# PM3_01 layout from tools/audio/tb371fc-inspect-tfa-slots.py and TfaFileDsc,
# TfaVolumeStepMax2File from the kernel's tfa98xx_parameters.h.
assert "fw_name=tfa98xx_QS.cnt" in (etc/"init/init.tb371fc.audio.rc").read_text()
b = (vendor/"firmware/tfa98xx_QS.cnt").read_bytes()
assert b[:6] == b"PM3_01"
assert struct.unpack_from("<II", b, 6) == (len(b), zlib.crc32(b[14:]))
def ref_at(i):
    tag, = struct.unpack_from("<I", b, i)
    pos = tag & 0xffffff
    assert pos < len(b)
    return tag >> 24, pos

def name(i):
    tag, p = ref_at(i)
    assert tag == 3
    return b[p:b.index(b"\0",p)].decode("ascii")

def vsteps(start, n):
    for i in range(n):
        typ, f = ref_at(start + 4*i)
        if typ == 4 and b[f+8:f+14] == b"VP3_00":
            size, = struct.unpack_from("<I", b, f+4)
            data = b[f+8:f+8+size]
            assert size == len(data) and size >= 40
            assert struct.unpack_from("<I",data,8)[0] == zlib.crc32(data[12:])
            yield name(f), data[39]

devices = set()
for index in range(struct.unpack_from("<H", b, 40)[0]):
    typ, dev = ref_at(46 + 4*index)
    assert typ == 0
    addr = b[dev+2]
    common = list(vsteps(dev+12, b[dev]))
    for i in range(b[dev]):
        tag, p = ref_at(dev+12+4*i)
        if tag == 1 and name(p+4) == "music":
            assert addr not in devices
            devices.add(addr)
            files = common + list(vsteps(p+8, b[p]-1))
            print(hex(addr), name(dev+8), "music VP3 filename, NrOfVsteps", files)
            assert len(files) == 1
assert devices == {0x34,0x35,0x36,0x37}
for file in sorted((root/"luna-live").glob("pcm-*.txt")):
    for line in file.read_text().splitlines():
        fields = line.split()
        if fields[:2] == ["56","yes"]:
            rate_index = fields.index("44100")
            print(file.name, "track56 G/L/R/VS/PortVol dB", *fields[rate_index+5:rate_index+10])
