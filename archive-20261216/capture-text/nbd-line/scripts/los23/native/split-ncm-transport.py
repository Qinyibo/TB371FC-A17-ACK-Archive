"""Split the audited NCM gzip streams into individually verified 8 MiB chunks."""

import hashlib
from pathlib import Path
import sys


transport = Path(sys.argv[1])
chunks = transport / "chunks"
chunks.mkdir()
expected = {
    name: digest
    for digest, name in (line.split() for line in (transport / "transport.sha256").read_text().splitlines())
}
rows = []
for name in ("system", "vendor", "data"):
    total = hashlib.sha256()
    with (transport / f"{name}.gz").open("rb") as source:
        for index, chunk in enumerate(iter(lambda: source.read(8 * 1024 * 1024), b"")):
            sequence = f"{index:05d}"
            total.update(chunk)
            (chunks / f"{name}.{sequence}.gz").write_bytes(chunk)
            rows.append(f"{name} {sequence} {len(chunk)} {hashlib.sha256(chunk).hexdigest()}\n")
    if total.hexdigest() != expected[f"{name}.gz"]:
        raise ValueError(f"Source digest changed for {name}")
(transport / "chunk-list").write_text("".join(rows))
