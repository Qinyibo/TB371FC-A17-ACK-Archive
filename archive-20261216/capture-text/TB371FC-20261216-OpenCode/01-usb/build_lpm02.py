#!/usr/bin/env python3
"""Build boot-lpm02.img offline: boot-qmp01.img (current tested boot_a) + single DTB property.
No device access. Verifies base hashes, empty repack identity, normalized DTB diff,
payload isolation, and re-unpack hashes.
"""
import hashlib, shlex, shutil, subprocess, sys
from pathlib import Path

BIN = "/mnt/aosp17/aosp17-qpr2-work/out/host/linux-x86/bin"
BASE_IMG = Path("/mnt/d/capture/TB371FC-20261216-OpenCode/04-qmp/boot-qmp01/boot-qmp01.img")
T = Path("/mnt/d/capture/TB371FC-20261216-OpenCode/01-usb/boot-lpm02")
TARGET = Path("/soc@0/usb@a6f8800/usb@a600000")
PROP = "snps,usb2-gadget-lpm-disable"
EXPECT = {
    "boot-qmp01.img": "3a376b41672bd28a7bafb423257abe2fcdf22b0468c5a18b66cac09297e388e6",
    "dtb": "9e189187afc7e73bc4d55098813db7f092b15ee759b2f1eaf9dc165c5055abe3",
    "ramdisk": "1614487ca0978b54019c02d242b62e4a537ab4e585df342b0cd5a080d3054ea4",
    "kernel": "edad336f411940bc36f1573cc6941d546f7f2856a275ee4fa03d8e6c47a06e51",
}
LIMIT = 100663296

def digest(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, **kw)
    if r.returncode:
        sys.stderr.write("CMD FAIL: %s\n%s\n%s\n" % (cmd, r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace")))
        sys.exit(1)
    return r.stdout.decode("utf-8", "replace")

def with_output(a, out):
    r = list(a)
    i = 0
    while i < len(r):
        if r[i] in ("-o", "--output"):
            del r[i:i + 2]
        elif r[i].startswith("--output="):
            del r[i]
        else:
            i += 1
    return r + ["-o", str(out)]

def replace_arg(a, opt, val):
    i = a.index(opt)
    a[i + 1] = str(val)

def norm_dts(dtb, out):
    run(["/usr/bin/dtc", "-I", "dtb", "-O", "dts", "-o", str(out), str(dtb)])

def main():
    if digest(BASE_IMG) != EXPECT["boot-qmp01.img"]:
        sys.exit("base boot-qmp01 hash mismatch")
    if T.exists():
        shutil.rmtree(T)
    (T / "work").mkdir(parents=True)
    args_text = run([BIN + "/unpack_bootimg", "--boot_img", str(BASE_IMG), "--out", str(T / "work/base"), "--format=mkbootimg"])
    args_line = [l for l in args_text.splitlines() if l.strip().startswith("--header_version")][0]
    args = shlex.split(args_line)
    base = T / "work/base"
    for n in ("kernel", "ramdisk", "dtb"):
        if digest(base / n) != EXPECT[n]:
            sys.exit("base %s hash mismatch" % n)

    a0 = list(args)
    for opt, name in (("--kernel", "kernel"), ("--ramdisk", "ramdisk"), ("--dtb", "dtb")):
        replace_arg(a0, opt, base / name)
    empty = T / "work/empty.img"
    run([BIN + "/mkbootimg"] + with_output(a0, empty))
    identical = empty.read_bytes() == BASE_IMG.read_bytes()
    print("empty.boot identical=%s" % identical)
    if not identical:
        sys.exit("empty repack differs")

    # modify only DTB: decompile, insert one boolean property inside usb@a600000, recompile
    cand_dtb = T / "work/candidate_dtb"
    norm_dts(base / "dtb", T / "work/base.dts")
    base_dts = T / "work/base.dts"
    dts_text = base_dts.read_text()
    if dts_text.count(PROP) != 0:
        sys.exit("property already present in base")
    old_block = """\t\t\tusb@a600000 {
\t\t\t\tcompatible = \"snps,dwc3\";
\t\t\t\treg = <0x00 0xa600000 0x00 0xcd00>;
\t\t\t\tinterrupts = <0x00 0x85 0x04>;
\t\t\t\tiommus = <0x31 0x00 0x00>;
\t\t\t\tsnps,dis_u2_susphy_quirk;
\t\t\t\tsnps,dis_enblslpm_quirk;
\t\t\t\tsnps,dis-u1-entry-quirk;
\t\t\t\tsnps,dis-u2-entry-quirk;
"""
    new_block = old_block + "\t\t\t\t" + PROP + ";\n"
    if dts_text.count(old_block) != 1:
        sys.exit("usb@a600000 expected block occurrence=%d" % dts_text.count(old_block))
    cand_dts = T / "work/cand.dts"
    cand_dts.write_text(dts_text.replace(old_block, new_block))
    run(["/usr/bin/dtc", "-I", "dts", "-O", "dtb", "-o", str(cand_dtb), str(cand_dts)])
    # normalized DTS diff: must be exactly one added property line
    norm_dts(cand_dtb, T / "work/cand-check.dts")
    if (T / "work/cand-check.dts").read_text().count(PROP + ";") != 1:
        sys.exit("property not added")
    print("dtb.prop_present=yes node=%s prop=%s" % (TARGET, PROP))
    print("base_dtb_sha=%s" % digest(base / "dtb"))
    print("candidate_dtb_sha=%s" % digest(cand_dtb))
    print("candidate_dtb_size=%d" % cand_dtb.stat().st_size)
    d = subprocess.run(["diff", "-u", str(base_dts), str(T / "work/cand-check.dts")], capture_output=True, text=True)
    (T / "work/dtb.diff").write_text(d.stdout)
    added = [l for l in d.stdout.splitlines() if l.startswith("+") and not l.startswith("+++")]
    removed = [l for l in d.stdout.splitlines() if l.startswith("-") and not l.startswith("---")]
    print("dts_diff_added_lines=%d removed_lines=%d" % (len(added), len(removed)))
    if len(added) != 1 or removed or PROP not in added[0]:
        sys.exit("normalized DTS diff not single property: added=%r removed=%r" % (added, removed))
    print("dts_diff_added=%s" % added[0])

    # repack
    a1 = list(args)
    for opt, name in (("--kernel", base / "kernel"), ("--ramdisk", base / "ramdisk"), ("--dtb", cand_dtb)):
        replace_arg(a1, opt, name)
    cand = T / "boot-lpm02.img"
    run([BIN + "/mkbootimg"] + with_output(a1, cand))
    if cand.stat().st_size > LIMIT:
        sys.exit("candidate exceeds boot_a size limit")
    print("candidate.boot size=%d sha256=%s" % (cand.stat().st_size, digest(cand)))

    # re-unpack candidate and compare payloads
    check = T / "work/check"
    args2_text = run([BIN + "/unpack_bootimg", "--boot_img", str(cand), "--out", str(check), "--format=mkbootimg"])
    args2_line = [l for l in args2_text.splitlines() if l.strip().startswith("--header_version")][0]
    norm_args1 = args_line.replace(str(base) + "/", "")
    norm_args2 = args2_line.replace(str(check) + "/", "")
    same_args = norm_args2 == norm_args1
    same_kernel = digest(check / "kernel") == EXPECT["kernel"]
    same_ramdisk = digest(check / "ramdisk") == EXPECT["ramdisk"]
    same_dtb = digest(check / "dtb") == digest(cand_dtb)
    print("verify args_same=%s kernel_same=%s ramdisk_same=%s dtb_same=%s" % (same_args, same_kernel, same_ramdisk, same_dtb))
    if not (same_args and same_kernel and same_ramdisk and same_dtb):
        sys.exit("repack payload verification failed")

if __name__ == "__main__":
    main()
