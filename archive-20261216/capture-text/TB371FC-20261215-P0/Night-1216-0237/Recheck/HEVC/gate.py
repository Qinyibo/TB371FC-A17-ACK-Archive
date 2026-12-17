import re
import sys
import xml.etree.ElementTree as ET

ROWS = [("编码", "AVC", "video/avc", "H264", "c2.v4l2.avc.encoder"),
        ("编码", "HEVC", "video/hevc", "HEVC", "c2.v4l2.hevc.encoder"),
        ("解码", "AVC", "video/avc", "H264", "c2.v4l2.avc.decoder"),
        ("解码", "HEVC", "video/hevc", "HEVC", "c2.v4l2.hevc.decoder")]
KIND = {"编码": "encoder", "解码": "decoder"}
EXPMAP = {"kH264Encoder": "c2.v4l2.avc.encoder",
          "kHEVCEncoder": "c2.v4l2.hevc.encoder",
          "kH264Decoder": "c2.v4l2.avc.decoder",
          "kHEVCDecoder": "c2.v4l2.hevc.decoder"}

def rd(p):
    with open(p, encoding="utf-8") as f:
        return f.read()

try:
    xml, base, cand, names = (rd(p) for p in ("live.xml", "base.cpp", "candidate.cpp", "candidate-names.txt"))
except Exception as e:
    print("失败: 输入读取失败:", e)
    sys.exit(1)

try:
    root = ET.fromstring(xml)
    if root.tag != "MediaCodecs":
        raise ValueError("根节点非MediaCodecs")
    xs = {}
    for sec in ("Encoders", "Decoders"):
        el = root.find(sec)
        if el is None:
            raise ValueError("缺少" + sec)
        xs[sec] = [(m.get("name"), m.get("type")) for m in el.findall("MediaCodec")]
except Exception as e:
    print("失败: XML损坏:", e)
    sys.exit(1)

def strip(s):
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    return re.sub(r"//[^\n]*", "", s)

CALL = r"builder\s*\.\s*(encoder|decoder)\s*\(\s*V4L2ComponentName::(\w+)\s*,\s*VideoCodec::(\w+)"
def calls(s):
    return re.findall(CALL, strip(s))

b, c = calls(base), calls(cand)
errs = []
if len(b) < 4 or len(c) < 4:
    errs.append("C++ builder调用解析不完整或输入损坏")
mapd = dict(re.findall(r"V4L2ComponentName::(k\w+)\s*=\s*\"([^\"]+)\"", names))
if "kHEVCEncoder" not in mapd:
    errs.append("映射错误: 缺少kHEVCEncoder")
for sym, val in mapd.items():
    if sym in EXPMAP and val != EXPMAP[sym]:
        errs.append("映射错误: %s=%s" % (sym, val))

def has(lst, k, codec, sym):
    return any(x[0] == k and x[1] == sym and x[2] == codec for x in lst)

SYM = {v: k for k, v in EXPMAP.items()}
res = {}
for label, codec, mime, enum, name in ROWS:
    k = KIND[label]
    sec = "Encoders" if k == "encoder" else "Decoders"
    x = 1 if any(n == name and t == mime for n, t in xs[sec]) else 0
    res[(label, codec)] = (x, 1 if has(b, k, enum, SYM[name]) else 0,
                           1 if has(c, k, enum, SYM[name]) else 0)

ce = [s for k, s, co in c if k == "encoder" and co == "HEVC"]
if ce and ce[0] != "kHEVCEncoder":
    errs.append("映射错误: 候选HEVC编码未使用kHEVCEncoder")
hevc_c = res[("编码", "HEVC")][2]
if not hevc_c and re.search(r"builder\s*\.\s*encoder\s*\(\s*V4L2ComponentName::kHEVCEncoder", cand):
    errs.append("候选HEVC编码注册被注释")

for label, codec, mime, enum, name in ROWS:
    r = res[(label, codec)]
    print("%s %s XML=%d base=%d candidate=%d" % (label, codec, r[0], r[1], r[2]))
    want = (0, 0, 1) if (label, codec) == ("编码", "HEVC") else (1, 1, 1)
    for i, tag in enumerate(("XML", "base", "candidate")):
        if r[i] != want[i]:
            errs.append("%s %s %s期望%d实际%d" % (label, codec, tag, want[i], r[i]))

if res[("编码", "HEVC")][1]:
    errs.append("参考已注册HEVC编码")
if res[("编码", "HEVC")][2] == 0:
    errs.append("候选未注册HEVC编码")
if res[("编码", "HEVC")][0]:
    errs.append("XML已增HEVC编码")

if errs:
    for e in dict.fromkeys(errs):
        print("失败:", e)
    sys.exit(1)
print("通过: 仅HEVC编码为XML=0 base=0 candidate=1，其余三项均为1/1/1")
