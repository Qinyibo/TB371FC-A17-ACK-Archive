from hashlib import file_digest
from pathlib import Path

target = Path("D:/capture/test-228-ueventd-lights")
source = Path("D:/capture/test-219-ack-fbe-scratch-data")
expected_input = "860d4db8e35ab7a3ef587753916831ab6b552e5a9bf04e07248265d699d5858d"
expected_original = "b08b1c213f00078be587f28bfeed298f2db80f1e36f463d266d28f38d25cd016"
candidate = target / "vendor-228.img"
backup = source / "vendor-a-before.img"
assert backup.stat().st_size == 899739648 and candidate.stat().st_size == 537174016
with backup.open("rb") as original:
    assert file_digest(original, "sha256").hexdigest() == expected_original
    with candidate.open("rb") as payload:
        digest = file_digest(payload, "sha256")
    assert digest.hexdigest() == expected_input
    original.seek(candidate.stat().st_size)
    for chunk in iter(lambda: original.read(4 << 20), b""):
        digest.update(chunk)
original_writer = source / "scoped-vendor-twrp.sh"
writer = original_writer.read_text()
for old, new in [
    ("vendor-219.img", "vendor-228.img"),
    ("8afa95f5afaa3590a79ba98cc16c0b0b863a926198c4906ab33e7f7079274d18", expected_input),
    ("537169920", str(candidate.stat().st_size)),
]:
    assert writer.count(old) == 1
    writer = writer.replace(old, new)
(target / "scoped-vendor-twrp.sh").write_text(writer, newline="\n")
(target / "vendor-full-after.sha256").write_text(digest.hexdigest() + "\n", newline="\n")
print(digest.hexdigest())