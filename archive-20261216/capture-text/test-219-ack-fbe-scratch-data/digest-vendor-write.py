import hashlib
from pathlib import Path
root = Path(__file__).resolve().parent
candidate = root / "vendor-219.img"
backup = root / "vendor-a-before.img"
with candidate.open("rb") as file, backup.open("rb") as source:
    digest = hashlib.file_digest(file, "sha256")
    assert digest.hexdigest() == "8afa95f5afaa3590a79ba98cc16c0b0b863a926198c4906ab33e7f7079274d18"
    source.seek(candidate.stat().st_size)
    for region in iter(lambda: source.read(4 << 20), b""):
        digest.update(region)
result = digest.hexdigest()
root.joinpath("vendor-full-after.sha256").write_text(result + "\n", encoding="ascii")
print(result)
