from pathlib import Path
import difflib,sys,shutil,subprocess,os
v,u,m=map(Path,sys.argv[1:])
w=Path.cwd()/'ufs-input'
w.mkdir()
paths=('etc/fstab.tb371fc','etc/fstab.qcom','etc/init/hw/init.target.rc','etc/init/init.tb371fc.memfd.rc','etc/init/hw/init.qcom.rc','etc/vintf/manifest.xml')
for path in paths:
    (w/path).parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(v/path,w/path)
def emit(path, data):
    src=(v/path).read_text()
    assert src and src!=data
    return ''.join(difflib.unified_diff(src.splitlines(True),data.splitlines(True),fromfile='a/'+path,tofile='b/'+path,n=2))
def just(s,a,b):
    if s.count(a)!=1:
        sys.exit('context drift '+a)
    return s.replace(a,b)
def range_cut(s,start,end):
    return just(s,s[s.index(start):s.index(end,s.index(start))],'')
def rows(data,part):
    return [s.split() for s in data.splitlines() if s.startswith('/') and s.split()[1]==part]
patch=''
assert (u/paths[0]).samefile(u/paths[1])
for path in paths[:2]:
    src=(v/path).read_text()
    old=(u/path).read_text()
    for part in ('/metadata','/data','/misc'):
        assert len(rows(old,part))==1 and rows(old,part)==rows(src,part)
    for vol,part in [('modem','/vendor/firmware_mnt'),('dsp','/vendor/dsp'),('bluetooth','/vendor/bt_firmware')]:
        row,=rows(old,part)
        assert not rows(src,part) and row[0]=='/dev/block/by-name/'+vol
        assert 'ro' in row[3].split(',') and row[4]=='wait,slotselect'
        src+=' '.join(row)+'\n'
    assert 'formattable' not in src and not rows(src,'/mnt/vendor/persist')
    patch+=emit(path,src)
t=paths[2]
x=(u/t).read_text()
assert 'soc/1d84000.ufshc' not in x and x.count('symlink /dev/block/platform/soc@0/1d84000.ufshc /dev/block/bootdevice')==1
x=just(x,'setprop sys.usb.controller a600000.dwc3','setprop sys.usb.controller a600000.usb')
x=range_cut(x,'on early-init\n    # Audio & Core modules','    wait /dev/block/platform/soc@0/1d84000.ufshc')
x=just(x,'    wait /dev/block/platform/soc@0/1d84000.ufshc','on init\n    wait /dev/block/platform/soc@0/1d84000.ufshc')
x=range_cut(x,"    # Enable WLAN cold boot calibration","    #Spinel code for OSPURCET-199")
x=range_cut(x,'    # Load all wlan drivers','    #Spinel code for OSPINEL-354')
assert 'qca_cld3' not in x
patch+=emit(t,x)
t=paths[3]
x=(v/t).read_text()
x=range_cut(x,'# A16 ueventd','    chown system system /dev/block/sda5')
x=just(x,'    chown system system /dev/block/sda5','on post-fs\n    chown system system /dev/block/sda5')
x=just(x,'    mount vfat /dev/block/by-name/modem_a /vendor/firmware_mnt\n','')
assert 'sys.use_memfd true' in x and 'chmod 0660 /dev/block/sda5' in x
patch+=emit(t,x)
t=paths[4]
x=(v/t).read_text()
x=range_cut(x,'  # create symlink for vendor mount points','  # Change ownership of hw_recovery')
x=range_cut(x,'    # Load WIGIG platform driver','on init\n')
x=range_cut(x,'on property:vendor.wifi.ftmd.load=true','service cnss-daemon')
patch+=emit(t,x)
Path('native-ufs.patch').write_text(patch)
for f in [Path('native-ufs.patch'),m/'retire-services.patch']:
    subprocess.run(['patch','-p1','--fuzz=0','--batch','--forward','--no-backup-if-mismatch','-i',str(f.resolve())],cwd=w,check=True)
assert (w/paths[0]).read_bytes()==(w/paths[1]).read_bytes()
assert not any(s in (w/paths[2]).read_text() for s in ('per_mgr','per_proxy','qca_cld3','a600000.dwc3'))
print('UFS comparison + retired-services dry staging PASS')
