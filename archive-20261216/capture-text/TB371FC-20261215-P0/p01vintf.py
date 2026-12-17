from p0device import *
cmd='cd / && test ! -e product/etc/vintf && test ! -e odm/etc/vintf && tar -cf - system/etc/vintf system_ext/etc/vintf vendor/etc/vintf apex/apex-info-list.xml apex/*/etc/vintf'
with open('vintf-'+sys.argv[1]+'.tar','xb') as out:
 sp.run(adb+['exec-out','su 0 sh -c '+shlex.quote(cmd)],stdout=out,check=True)
