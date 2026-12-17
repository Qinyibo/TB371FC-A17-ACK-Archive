#!/usr/bin/env python3
from pathlib import Path
import difflib, hashlib, shlex, subprocess, tempfile

base = Path("/var/tmp/ack-61865-build")
src = base / "src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a"
out = base / "out"
rel = Path("drivers/usb/gadget/function/f_fs.c")
repo = Path("/mnt/d/capture/test-281-native-fast-persistent/dot-github-handoff/checkout")
target = repo / "tools/ack-workflow/ufs-native-281/usb-r2/tb371fc-adb-keepawake-candidate.patch"
source = src / rel
orig = source.read_bytes()
before_obj = hashlib.sha256((out / rel.with_suffix(".o")).read_bytes()).hexdigest()
s = orig.decode("utf-8")
def replace(old, new):
    global s
    if s.count(old) != 1:
        raise RuntimeError("source anchor count: " + old[:65])
    s = s.replace(old, new, 1)
replace("#include <linux/module.h>\n", "#include <linux/module.h>\n#include <linux/of.h>\n#include <linux/pm_wakeup.h>\n")
replace('MODULE_IMPORT_NS("DMA_BUF");\n', '''MODULE_IMPORT_NS("DMA_BUF");

/* Development-only: keep the TB371FC available over configured USB ADB. */
static bool tb371fc_adb_keepawake;
module_param_named(tb371fc_adb_keepawake, tb371fc_adb_keepawake, bool, 0444);
MODULE_PARM_DESC(tb371fc_adb_keepawake,
		 "Keep TB371FC awake while its USB ADB function is configured");
''')
replace("\tstruct ffs_ep\t\t\t*eps;\n", "\tstruct ffs_ep\t\t\t*eps;\n\tstruct wakeup_source\t\t*adb_wake;\n")
replace('''	ret = _ffs_func_bind(c, f);
	if (ret && !--ffs_opts->refcnt)
		functionfs_unbind(func->ffs);

	return ret;
''','''	ret = _ffs_func_bind(c, f);
	if (ret) {
		if (!--ffs_opts->refcnt)
			functionfs_unbind(func->ffs);
		return ret;
	}

	if (tb371fc_adb_keepawake &&
	    of_machine_is_compatible("lenovo,tb371fc") &&
	    func->ffs->dev_name && !strcmp(func->ffs->dev_name, "adb") &&
	    func->gadget->dev.parent &&
	    !strcmp(dev_name(func->gadget->dev.parent), "a600000.usb")) {
		func->adb_wake = wakeup_source_register(NULL, "tb371fc-usb-adb");
		if (!func->adb_wake)
			dev_warn(&func->gadget->dev, "cannot register ADB wake source\\n");
	}

	return 0;
''')
replace('''	if (alt > MAX_ALT_SETTINGS)
		return -EINVAL;

	if (ffs->func)
		ffs_func_eps_disable(ffs->func);
''','''	if (alt > MAX_ALT_SETTINGS)
		return -EINVAL;

	if (ffs->func) {
		ffs_func_eps_disable(ffs->func);
		__pm_relax(ffs->func->adb_wake);
	}
''')
replace('''	ret = ffs_func_eps_enable(func);
	if (ret >= 0) {
		ffs_event_add(ffs, FUNCTIONFS_ENABLE);
''','''	ret = ffs_func_eps_enable(func);
	if (ret >= 0) {
		__pm_stay_awake(func->adb_wake);
		ffs_event_add(ffs, FUNCTIONFS_ENABLE);
''')
replace('''static void ffs_func_disable(struct usb_function *f)
{
	struct ffs_function *func = ffs_func_from_usb(f);
	struct ffs_data *ffs = func->ffs;
	unsigned long flags;

	if (ffs->func)
''','''static void ffs_func_disable(struct usb_function *f)
{
	struct ffs_function *func = ffs_func_from_usb(f);
	struct ffs_data *ffs = func->ffs;
	unsigned long flags;

	__pm_relax(func->adb_wake);
	if (ffs->func)
''')
replace('''	/* Drain any pending AIO completions */
	drain_workqueue(ffs->io_completion_wq);
''','''	wakeup_source_unregister(func->adb_wake);
	func->adb_wake = NULL;

	/* Drain any pending AIO completions */
	drain_workqueue(ffs->io_completion_wq);
''')
diff = ("diff --git a/{0} b/{0}\n".format(rel) + "".join(difflib.unified_diff(
    orig.decode().splitlines(keepends=True), s.splitlines(keepends=True),
    fromfile=f"a/{rel}", tofile=f"b/{rel}")))
with tempfile.TemporaryDirectory(prefix="tb371fc-ffs-wake-") as td:
    root = Path(td)
    cs = root / rel
    cs.parent.mkdir(parents=True)
    cs.write_bytes(orig)
    pp = root / "candidate.patch"
    pp.write_text(diff)
    subprocess.run(["git", "apply", "--check", str(pp)], cwd=root, check=True)
    subprocess.run(["git", "apply", str(pp)], cwd=root, check=True)
    assert cs.read_text() == s
    obj_rel = rel.with_suffix(".o")
    cmdfile = out / obj_rel.parent / ("." + obj_rel.name + ".cmd")
    line = cmdfile.read_text().splitlines()[0]
    key = f"savedcmd_{obj_rel} := "
    assert line.startswith(key)
    args = shlex.split(line[len(key):])
    assert args[0] == "clang" and args.count("-o") == 1 and args.count(str(source)) == 1
    assert not set(args) & {";", "&&", "||", ">", "|"}
    args[0] = "/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin/clang"
    args[1:1] = ["-iquote", str(source.parent)]
    obj = root / "f_fs.o"
    args[args.index("-o")+1] = str(obj)
    args[args.index(str(source))] = str(cs)
    for i, arg in enumerate(args):
        if arg.startswith("-Wp,-MMD,"):
            args[i] = "-Wp,-MMD," + str(root / "f_fs.d")
    subprocess.run(args, cwd=out, check=True)
    blob = obj.read_bytes()
    assert blob[:4] == b"\x7fELF" and int.from_bytes(blob[18:20],"little") == 183
    assert b"tb371fc-usb-adb" in blob and b"tb371fc_adb_keepawake" in blob
    assert source.read_bytes() == orig
    assert hashlib.sha256((out / obj_rel).read_bytes()).hexdigest() == before_obj
    print("CLANG22 ARM64 candidate object bytes", len(blob), "sha256", hashlib.sha256(blob).hexdigest())
    if target.exists():
        assert target.read_text() == diff
    else:
        target.write_text(diff)
print("Patch matches ACK, isolated object compiled; no baseline modifications or device operations.")
