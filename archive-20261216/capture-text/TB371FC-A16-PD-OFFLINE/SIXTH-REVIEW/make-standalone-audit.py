from pathlib import Path
import sys
base, helper, out = (Path(p) for p in sys.argv[1:])
s=base.read_text().replace("import importlib.util\n","")
x=helper.read_text()
p=x.index("def parse_fdt("); q=x.index("\ndef make_dtso",p)
s=s.replace("def check_props(nodes):",x[p:q]+"\ndef check_props(nodes):")
s=s.replace("len(args)==6","len(args)==5").replace(" FDT_HELPER.py","").replace("base, dtbo, pd, torch, parser, boot = args","base, dtbo, pd, torch, boot = args\n    print(status(h(boot.read_bytes())), flush=True)")
a=s.index("    spec=importlib.util.spec_from_file_location")
b=s.index("    n0=parse",a)
s=s[:a]+"    parse=parse_fdt\n"+s[b:]
s=s.replace("        print(status(h(boot.read_bytes())))\n","")
s=s.replace("def need(", "def assert_ok(") if False else s.replace("    need(", "    assert_ok(")
assert "exec_module" not in s and "importlib" not in s
out.write_text(s)
