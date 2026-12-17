from gate2 import root,run,battery
out=root/'policy'
out.mkdir()
for part, files in {
    'system':['plat_sepolicy','mapping/30.0','mapping/30.0.compat'],
    'system_ext':['system_ext_sepolicy','mapping/30.0','mapping/30.0.compat'],
    'product':['product_sepolicy','mapping/30.0'],
    'vendor':['plat_pub_versioned','vendor_sepolicy']}.items():
    for name in files:
        battery('device')
        filename='/'+part+'/etc/selinux/'+name+'.cil'
        target=out/(part+'-'+name.replace('/','-')+'.cil')
        run('pull',filename,str(target),timeout=30)
        import hashlib
        assert hashlib.sha256(target.read_bytes()).hexdigest()==run('shell','sha256sum '+filename).split()[0]
