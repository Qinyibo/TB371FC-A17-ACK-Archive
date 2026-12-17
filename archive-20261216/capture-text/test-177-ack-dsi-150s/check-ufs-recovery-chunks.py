from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest
import json
from pathlib import Path
import sys
from time import monotonic

root = Path(sys.argv[1])
out = Path(sys.argv[2])
meta = json.loads((root / "manifest.json").read_text(encoding="utf-8-sig"))
parts = meta["parts"]
start = 0
for part in parts:
    if part["start"] != start:
        sys.exit(f"Noncontiguous partition chunk: {part['file']}")
    start += part["raw_bytes"]
if start != meta["expanded_size"]:
    sys.exit("Expanded size mismatch")
def verify(part):
    path = root / part["file"]
    if path.stat().st_size != part["size"]:
        sys.exit(f"Wrong length: {path.name}")
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != part["sha256"]:
            sys.exit(f"Wrong SHA-256: {path.name}")
start = monotonic()
with ThreadPoolExecutor(max_workers=2) as pool:
    for count, _ in enumerate(pool.map(verify, parts), 1):
        if count % 64 == 0:
            print(f"Verified {count}/{len(parts)}", flush=True)
report = {"source": str(root), "parts_verified": len(parts), "expanded_size": meta["expanded_size"],
          "manifest_sha256": file_digest((root / "manifest.json").open("rb"), "sha256").hexdigest(),
          "elapsed_seconds": round(monotonic() - start, 2)}
with out.open("x", encoding="utf-8") as f:
    json.dump(report, f, indent=2)
    f.write("\n")
print(json.dumps(report), flush=True)

