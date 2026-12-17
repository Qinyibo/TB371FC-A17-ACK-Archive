from pathlib import Path
import hashlib
s=Path('wow2.py').read_text().replace("../../System-USB-ANR/link-cycle","timer-only").replace('1f756781ab1c87400b2091cecc95c50cece75fa623f789f5f62bade58f496fc9',hashlib.sha256(Path('timer-only').read_bytes()).hexdigest()).replace("tmp+'/link-cycle'","tmp+'/timer-only'")
s=s.replace('   assert gone.wait(timeout=13)==0', '''   import concurrent.futures as futures
   with futures.ThreadPoolExecutor(max_workers=1) as pool:
    marker=pool.submit(task.stdout.readline).result(timeout=6)
    assert marker.strip()=="alarm armed",marker[:64]
   print('RTC armed; Android USB HAL reset')
   sh('svc usb resetUsbGadget',tls,timeout=22)
   assert gone.wait(timeout=20)==0''').replace('task.communicate(timeout=8)','task.communicate(timeout=22)')
Path('wow3.py').write_text(s)
