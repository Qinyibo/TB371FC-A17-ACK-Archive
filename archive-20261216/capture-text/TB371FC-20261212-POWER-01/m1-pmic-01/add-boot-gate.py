from pathlib import Path
for name in ('gate','early','post'):
    p=Path('m1-kernel-'+name+'.py')
    s=p.read_text(encoding='ascii')
    assert 'static01' not in s
    s=s.replace("'native122','perfetto122'", "'native122','perfetto122','static01'")
    if name=='gate':
        i=s.index("    else:\n        base=work/'boot-native122.img'")
        s=s[:i]+"""    elif tag=='static01':
        work=root/'m1-pmic-01'
        marker=work/(tag+'-checked.json')
        base=root/'m1-btf-01'/'boot-perfetto122.img'
        prev='37f146cb316808ccfc0203c012e9436870b27e96d67a4fd298001152593d047e'
        n=64135168
        require(digest=='7211dae63149ade9271575734043c5f294eb93188b48d006f6f3d16d3b6d7191' and int(size)==64135168,'unexpected static DT')
"""+s[i:]
    else:
        s=s.replace("tag,=sys.argv[1:]", """tag,=sys.argv[1:]
if tag=='static01':
    work=root/'m1-pmic-01'""")
    compile(s,str(p),'exec')
    p.write_text(s,encoding='ascii')
