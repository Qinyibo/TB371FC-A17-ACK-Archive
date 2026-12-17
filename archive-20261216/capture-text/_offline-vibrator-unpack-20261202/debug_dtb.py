from pathlib import Path
dtb = Path(r"D:\capture\_offline-vibrator-unpack-20261202\payload\board.dtb").read_bytes()
needles = [b"haptic", b"Haptic", b"vibra", b"Vibrator", b"qti-hap", b"pm8150b", b"pm8150", b"c000", b"vdd_hap", b"actuator-type", b"lra"]
for n in needles:
    idxs = []
    start = 0
    while True:
        i = dtb.find(n, start)
        if i < 0:
            break
        idxs.append(i)
        start = i + 1
        if len(idxs) >= 8:
            break
    print(f"{n!r}: count_first8={len(idxs)} idxs={idxs}")
    for i in idxs[:3]:
        lo = max(0, i-24)
        hi = min(len(dtb), i+len(n)+32)
        frag = dtb[lo:hi]
        print("   ", frag)
# also print some node names containing pmic or spmi
import re
# strings
strs = []
cur = bytearray()
for b in dtb:
    if 32 <= b <= 126:
        cur.append(b)
    else:
        if len(cur) >= 6:
            strs.append(cur.decode("ascii"))
        cur = bytearray()
hits = [s for s in strs if re.search(r"haptic|vibra|pm8150|hap_|qti-hap|spmi", s, re.I)]
print("printable strings hits:", len(hits))
for s in hits[:80]:
    print(" STR", s)
