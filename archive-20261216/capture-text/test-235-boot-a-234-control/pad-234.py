import hashlib
from pathlib import Path
import shutil
import sys

source = Path(sys.argv[1])
image = Path(sys.argv[2])
expected = sys.argv[3]
capacity = 100663296
length = source.stat().st_size
if not (0 < length < capacity):
    raise SystemExit("Unexpected 234 image length")
with source.open("rb") as stream:
    if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
        raise SystemExit("234 image hash mismatch")
    stream.seek(0)
    with image.open("xb") as padded:
        shutil.copyfileobj(stream, padded)
        padded.truncate(capacity)
with image.open("rb") as padded:
    actual = hashlib.file_digest(padded, "sha256").hexdigest()
with image.open("rb") as padded:
    if hashlib.sha256(padded.read(length)).hexdigest() != expected:
        raise SystemExit("Padded prefix differs")
    if any(padded.read(1024 * 1024).strip(b"\0") for _ in range((capacity - length + 1048575) // 1048576)):
        raise SystemExit("Unexpected bytes in boot padding")
print(actual)