import hashlib
from pathlib import Path
import struct

out = Path('D:/capture/test-277-ordinary-no-dsi-delay')
image = (out.parent/'test-273-ack-android-ordinary-boot/test-273-normal-android.img').read_bytes()
assert len(image) == 96 * 1024**2 and image[:8] == b'ANDROID!'
assert struct.unpack_from('<II', image, 36) == (4096, 2)
assert hashlib.sha256(image).hexdigest() == '1346ca68f73ca231878100f24a6b1c24f232b3dbc773af6fe36abda257d90889'
field = image[64:576]
assert not any(image[608:1632])
args, padding = field.split(b'\0', 1)
assert not any(padding)
parameter = b' tb371fc_dsi_delay_ms=8000'
assert args.count(parameter) == 1
new_args = args.replace(parameter, b'', 1)
assert new_args.split() == [value for value in args.split() if value != parameter[1:]]
assert len(new_args) < len(field)
updated = image[:64] + new_args.ljust(len(field), b'\0') + image[576:]
assert len(updated) == len(image)
with (out/'test-277-normal-no-dsi-delay.img').open('xb') as stream:
    stream.write(updated)
reopened = (out/'test-277-normal-no-dsi-delay.img').read_bytes()
assert reopened == updated and reopened[:64] == image[:64] and reopened[576:] == image[576:]
digest = hashlib.sha256(reopened).hexdigest()
(out/'SHA256SUMS').write_text(f'{digest}  test-277-normal-no-dsi-delay.img\n', encoding='ascii')
print(digest)