from pathlib import Path as P
import os,subprocess as sp,difflib
out=P(os.environ["out45"])
for name,source,after,path,subject,description in [
 ('01-gauge',P(os.environ["gauge"]),P("mm8013.c"),'drivers/power/supply/mm8013.c','power: supply: mm8013: account for the board USB supplier',
  'On TB371FC, CHG remains asserted at zero measured charge flow.\nQuery the designated supplier for external power and use the signed\ncurrent. Carry supplier and gauge errors to the caller.'),
 ('02-usb',P("orig-charge.c"),P('tb371fc_charge_report.c'),'charge/tb371fc_charge_report.c','power: supply: tb371fc: register the battery as a consumer',
  'Use the power supply relationship to notify the gauge when the USB\ninput changes. Drop the reverse gauge lookup and freeze the observer\nwhile suspended. The monitor only reads the power path.'),
 ('03-order',P(os.environ["up"])/'boot.load',P("boot.load"),'aosp17/kernel/unified/boot.load','tb371fc: register the USB supplier before the fuel gauge',
  'Register the observer first so the gauge can read its supplier\non initial notification.')]:
 data=source.read_bytes()
 before=data.decode().splitlines(keepends=True)
 afterlines=after.read_bytes().decode().splitlines(keepends=True)
 patch='Subject: [PATCH] '+subject+'\n\n'+description+'\n\n---\ndiff --git a/'+path+' b/'+path+'\n'
 patch+=''.join(difflib.unified_diff(before,afterlines,fromfile='a/'+path,tofile='b/'+path))
 (out/(name+'.patch')).write_bytes(patch.encode())
 root=P('apply-check')/name
 f=root/path
 f.parent.mkdir(parents=True,exist_ok=True)
 f.write_bytes(data)
 sp.run(['git','apply','--whitespace=error',str(out/(name+'.patch'))],cwd=root,check=True)
 assert f.read_bytes()==after.read_bytes(),name
 print('byte match',name)
