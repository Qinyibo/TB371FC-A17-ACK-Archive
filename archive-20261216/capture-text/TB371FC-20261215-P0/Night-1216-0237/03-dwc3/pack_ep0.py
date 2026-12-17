import gzip
import hashlib
import shlex
import shutil
import subprocess
import sys
import zlib
from pathlib import Path

LIMIT = 100663296
EXPECT = {
    "dtb": "9e189187afc7e73bc4d55098813db7f092b15ee759b2f1eaf9dc165c5055abe3",
    "ramdisk": "c45fccade7b90f57064c893d4a892c1cd8a7f565f3d69d43d05e506bdc298d65",
    "kernel": "edad336f411940bc36f1573cc6941d546f7f2856a275ee4fa03d8e6c47a06e51",
    "boot-dp.img": "ab22a4b20df7cc7a462092ad1e68d57143e01b9769ddebd7467ba0dd8988ef5a",
}


def fail(message):
    print("ERROR: " + message, file=sys.stderr)
    sys.exit(1)


def digest(path):
    value = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1048576), b""):
            value.update(block)
    return value.hexdigest()


def run(command):
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode:
        fail("command failed: " + command[0] + " rc=" + str(result.returncode))
    return result.stdout


def unpack(image, dest):
    dest.mkdir(parents=True)
    args = shlex.split(
        run(
            [
                "unpack_bootimg",
                "--boot_img",
                str(image),
                "--out",
                str(dest),
                "--format=mkbootimg",
            ]
        )
    )
    if args and args[0] == "mkbootimg":
        args = args[1:]
    for option in ("--kernel", "--ramdisk", "--dtb"):
        if option not in args or args.index(option) + 1 >= len(args):
            fail("bad " + option + " argument")
        if Path(args[args.index(option) + 1]).resolve() != (dest / option[2:]).resolve():
            fail("bad " + option + " argument")
    if (
        "--header_version" not in args
        or args.index("--header_version") + 1 >= len(args)
        or args[args.index("--header_version") + 1] != "2"
    ):
        fail("boot header is not v2")
    return args


def with_output(args, out):
    args = list(args)
    for option in ("--output", "-o"):
        if option in args:
            index = args.index(option)
            del args[index:index + 2]
    return [item for item in args if not item.startswith("--output=")] + ["-o", str(out)]


def norm(args):
    result = []
    index = 0
    while index < len(args):
        if args[index] in ("--kernel", "--ramdisk", "--dtb"):
            result += [args[index], "<payload>"]
            index += 2
        else:
            result.append(args[index])
            index += 1
    return result


def stats(label, path, rows):
    rows.append("%s: size=%d sha256=%s" % (label, path.stat().st_size, digest(path)))


def check_kernel_image(path):
    if path.stat().st_size == 0:
        fail("new kernel is empty")
    header = b""
    try:
        with gzip.open(path, "rb") as stream:
            header = stream.read(0x3C)
            while stream.read(1048576):
                pass
    except (OSError, EOFError, zlib.error) as error:
        fail("new kernel is not a valid gzip stream: " + str(error))
    if len(header) < 0x3C or header[0x38:0x3C] != b"ARM\x64":
        fail("new kernel is not an ARM64 Linux Image")


def cleanup(path):
    try:
        shutil.rmtree(path)
    except OSError as error:
        fail("failed to remove working directory: " + str(error))


def main():
    if len(sys.argv) != 4:
        fail("usage: pack_ep0.py BASE_BOOT NEW_KERNEL OUT_DIR")
    base = Path(sys.argv[1])
    new_kernel = Path(sys.argv[2])
    out = Path(sys.argv[3])
    if not base.is_file() or not new_kernel.is_file():
        fail("input file missing")
    if out.exists():
        fail("output directory already exists")
    if digest(base) != EXPECT["boot-dp.img"]:
        fail("unexpected base boot image")
    if digest(new_kernel) == EXPECT["kernel"]:
        fail("new kernel is identical to base kernel")
    if new_kernel.stat().st_size > LIMIT:
        fail("new kernel exceeds size limit")
    check_kernel_image(new_kernel)
    out.mkdir(parents=True)
    work = out / ".work"
    work.mkdir()
    rows = []
    try:
        base_args = unpack(base, work / "base")
        for name in ("kernel", "ramdisk", "dtb"):
            if digest(work / "base" / name) != EXPECT[name]:
                fail("base " + name + " hash mismatch")
        stats("base.boot", base, rows)
        for name in ("kernel", "ramdisk", "dtb"):
            stats("base." + name, work / "base" / name, rows)
        empty = work / "empty.img"
        run(["mkbootimg"] + with_output(base_args, empty))
        if empty.stat().st_size > LIMIT or empty.read_bytes() != base.read_bytes():
            fail("empty repack does not match base exactly")
        stats("empty.boot", empty, rows)
        candidate_args = list(base_args)
        candidate_args[candidate_args.index("--kernel") + 1] = str(new_kernel.resolve())
        candidate_input = work / "cand.img"
        run(["mkbootimg"] + with_output(candidate_args, candidate_input))
        if candidate_input.stat().st_size > LIMIT:
            fail("output boot image exceeds size limit")
        verified_args = unpack(candidate_input, work / "verify")
        if norm(verified_args) != norm(base_args):
            fail("boot parameters changed")
        verified_kernel = work / "verify" / "kernel"
        verified_ramdisk = work / "verify" / "ramdisk"
        verified_dtb = work / "verify" / "dtb"
        if digest(verified_kernel) != digest(new_kernel) or digest(verified_kernel) == EXPECT["kernel"]:
            fail("verified kernel wrong or unchanged")
        if digest(verified_ramdisk) != EXPECT["ramdisk"] or digest(verified_dtb) != EXPECT["dtb"]:
            fail("non-kernel payload changed")
        stats("new.Image.gz", new_kernel, rows)
        candidate = out / "boot.img"
        candidate_input.replace(candidate)
        stats("candidate.boot", candidate, rows)
        for name in ("kernel", "ramdisk", "dtb"):
            stats("verified." + name, work / "verify" / name, rows)
    finally:
        cleanup(work)
    print("\n".join(rows))
    print("OK: empty repack matched base; parameters and non-kernel payloads verified unchanged")


if __name__ == "__main__":
    main()
