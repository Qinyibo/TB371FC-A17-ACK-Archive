from PIL import Image
import os, glob, hashlib, struct
for p in sorted(glob.glob(r'D:\capture\TB371FC-20261216-OpenCode\09-charger\png-check\*.png')):
    raw = open(p, 'rb').read()
    im = Image.open(p)
    print(os.path.basename(p), 'fmt', im.format, 'size', im.size, 'mode', im.mode,
          'n_frames', getattr(im, 'n_frames', 1), 'info', im.info,
          'sha', hashlib.sha256(raw).hexdigest())
    # list PNG chunks and tEXt values
    off = 8
    chunks = []
    while off + 12 <= len(raw):
        ln = struct.unpack('>I', raw[off:off+4])[0]
        typ = raw[off+4:off+8].decode('latin1')
        data = raw[off+8:off+8+ln]
        if typ in ('IHDR','tEXt','zTXt','iTXt','PLTE','tRNS'):
            chunks.append((typ, ln, data[:200]))
        off += 12 + ln
        if typ == 'IEND':
            break
    for c in chunks:
        print('  chunk', c[0], c[1], repr(c[2]))
