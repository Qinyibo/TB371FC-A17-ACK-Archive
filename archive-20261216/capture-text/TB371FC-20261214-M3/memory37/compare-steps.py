from pathlib import Path as P
import csv,re,sys,os
cap=P(os.environ['capture'])
logs=list(csv.DictReader((cap/'boots.tsv').open(encoding='utf8'),delimiter='\t'))
def one(suffix):
 [match]=[x for x in logs if x['file'].replace('\\','/').endswith(suffix)]
 return match
def actual():
 s=(cap/'boot.log').read_text()
 r=re.search(r'Memory: (\d+)K/(\d+)K available \((\d+)K kernel code, (\d+)K rwdata, (\d+)K rodata, (\d+)K init, (\d+)K bss, (\d+)K reserved, (\d+)K cma-reserved\)',s)
 d=dict(zip('free base code data rodata init bss reserved cma'.split(),r.groups()))
 d['initrd']=re.search(r'Freeing initrd memory: (\d+)K',s)[1]
 d['mem']=re.search(r'MemTotal:\s+(\d+) kB',s)[1]
 return d
table=[
 ('281',one('test-281-native-fast-persistent/normal-0/cdc.log')),
 ('281-adsp',one('dot-adsp-nativefw-7/normal-0/cdc.log')),
 ('A17-early',one('boot-control/ufs-early-return/kmsg')),
 ('A17-BTF',one('m1-btf-01/native122-live/kmsg')),
 ('A17-vsock',one('m1-btf-01/perfetto122-live/kmsg')),
 ('A17-live',actual())]
last=None
print('baseline\tearly-reserved\tinitrd-freed\tnet-early\tdelta\trodata\tearly-managed-in-use\tderived-MemTotal')
for name,row in table:
 assert int(row['base'])==8317952
 used=int(row['base'])-int(row['free'])-int(row['reserved'])-int(row['cma'])
 assert used>=0
 net=int(row['reserved'])-int(row['initrd'])
 print(name,row['reserved'],row['initrd'],net,0 if last is None else net-last,row['rodata'],used,int(row['base'])-net+int(row['init']),sep='\t')
 last=net
orig=int(one('test-281-native-fast-persistent/display-input-memory.txt')['mem'])
now=int(actual()['mem'])
assert orig-now==last-(int(table[0][1]['reserved'])-int(table[0][1]['initrd']))==8680
assert int(actual()['rodata'])-int(table[0][1]['rodata'])==8492
print('MemTotal delta 281 -> A17',orig-now,'KiB; remaining LOS -> 281',7701464-orig,'KiB')
