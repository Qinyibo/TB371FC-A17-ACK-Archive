from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess

repo = Path("/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification")
base = "/var/tmp/tb371fc-ack-usb-erofs.1JmPaL/stage1/payload/initramfs.cpio.gz"
gen = "/var/tmp/ack-61865-build/out/usr/gen_init_cpio"
seed = "/var/tmp/tb371fc-data-1g.fVj6Eq/data.gz"
known = Path("/mnt/d/capture/test-174-ack-usb-data1g")
with TemporaryDirectory(dir="/var/tmp", prefix="tb371fc-data-repro.") as tmp:
    out = Path(tmp) / "out"
    subprocess.run(["python3", "-B", repo / "tools/ack-workflow/prepare-usb-data-contrast.py",
                    base, gen, seed, out], check=True)
    for name, expected in (
        ("init", known / "inputs/init"),
        ("tb371fc-image-list", known / "inputs/tb371fc-image-list"),
        ("images.sha256", known / "images.sha256"),
        ("data.gz.nbd", known / "data.gz.nbd"),
        ("initramfs.cpio.gz", "/var/tmp/tb371fc-ack-usb-data1g.Y3Qoz8/payload/initramfs.cpio.gz"),
    ):
        subprocess.run(["cmp", out / name, expected], check=True)
    print("REPRO_MATCHED")

