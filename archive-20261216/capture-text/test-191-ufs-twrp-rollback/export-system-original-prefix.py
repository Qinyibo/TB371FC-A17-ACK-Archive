import hashlib
import importlib.util
import os
from pathlib import Path
import tempfile

out = Path(__file__).resolve().parent
repo = Path("<HOST-HOME>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification")
tool_path = repo / "tools/ack-workflow/export-ufs-logical-rollback.py"
spec = importlib.util.spec_from_file_location("partition_export", tool_path)
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)
source = Path("<HOST-HOME>/Documents/Codex/2026-11-28/lenovo-tb371fc-memory-optimization-rom-rom/work/TB371FC_ColorOS16_v27_r108_KB53_v1.9.2_KernelSU_FullROM_20261128")
target = "system_a"
candidate = Path("D:/capture/test-186-ufs-recovery-audit/system.img")
limit = candidate.stat().st_size
with candidate.open("rb") as stream:
    candidate_digest = hashlib.file_digest(stream, "sha256").hexdigest()
assert (limit, candidate_digest) == (1735544832, "688c8152d360d0895142d538e83107a4445abfefacc57ef1df8eff0ecddfa4c9")
assert limit % 4096 == 0 and limit < tool.PINNED[target][0]
archive = tool.SparseParts(source)
extents = tool.partition_extents(archive.prefix(), target, archive.expanded)
live = tool.partition_extents(tool.load_captured_prefix(out / "super-original-prefix.bin"),
                              target, archive.expanded)
assert extents == live == [(33554432, 9932111872)]
print("Verifying full original system_a against prior device readback", flush=True)
tool.verify(archive, extents, tool.PINNED[target], target)
destination = out / "system_a-original-prefix.raw"
tool.ensure_output_available(destination)
fd, partial = tempfile.mkstemp(prefix=".original-system-prefix-", dir=out)
try:
    with os.fdopen(fd, "wb") as stream:
        size, digest = tool.consume(archive, [(extents[0][0], limit)], stream)
        if size != limit:
            raise RuntimeError("Wrong prefix length")
        stream.flush()
        os.fsync(stream.fileno())
    os.link(partial, destination)
finally:
    Path(partial).unlink()
print(f"{destination.name} {size} sha256={digest}", flush=True)
(out / "system-original-prefix.sha256").write_text(f"{digest}  {destination.name}\n")