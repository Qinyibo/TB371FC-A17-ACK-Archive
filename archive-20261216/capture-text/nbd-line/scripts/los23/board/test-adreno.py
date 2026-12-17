import json
import os
from pathlib import Path
import re
import sys
import time

import serial

run = Path(os.environ["TB371FC_BOARD_RUN"]).resolve()
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "host"))
from device_helper import (
    FASTBOOT, await_value, fastboot_ready, invoke, receive_reply, runner,
    uploader, wait_for_stage2,
)


def main():
    reuse = '--reuse-image' in sys.argv[1:]
    output = run / ('test-002' if reuse else 'test-001')
    output.mkdir(exist_ok=False)
    candidate = run / 'candidate'
    image = candidate / 'tb371fc-source-recovery.img'
    digest, filename = (candidate / 'recovery.sha256').read_text().split()
    if image.name != filename:
        raise ValueError('Unexpected candidate manifest')
    if reuse:
        previous = json.loads((run / 'test-001/preflight.json').read_text())
        write = (run / 'test-001/flash.log').read_text()
        if previous['candidate_sha256'] != digest or 'Writing \'recovery_a\'' not in write or 'OKAY' not in write:
            raise RuntimeError('The existing same-device candidate is not attributable to test-001')
    else:
        runner.verify_image(image, digest)
    modules = [display / 'candidate/tb371fc-ktz8866.ko', display / 'candidate/panel-novatek-nt36523.ko']
    verified = [(p.name, *uploader.identify(p, display / 'candidate/modules.sha256')) for p in modules]
    target = await_value(12, fastboot_ready)
    (output / 'preflight.json').write_text(json.dumps({**target, 'candidate_sha256': digest}, indent=2) + '\n')
    if reuse:
        print('Reusing the GPU image already written to recovery_a', flush=True)
    else:
        flash = invoke(FASTBOOT, 'flash', 'recovery_a', str(image), timeout=40)
        (output / 'flash.log').write_text(flash)
        print(flash, end='', flush=True)
    reboot = invoke(FASTBOOT, 'reboot', 'recovery')
    (output / 'reboot-recovery.log').write_text(reboot)
    port, report = wait_for_stage2(output)
    (output / 'stage2-cdc-complete.log').write_bytes(report)
    problem = None
    with port:
        try:
            for name, data, sha, release in verified:
                if f'kernel: {release}'.encode() not in report:
                    raise RuntimeError(f'Unexpected running kernel for {name}')
                print(f'Loading {name}', flush=True)
                port.timeout = 0.025
                uploader.upload(port, name, data, sha, release, True)
                port.timeout = 0.12
            time.sleep(0.5)
            receive_reply(port, 'keepalive', output / 'keepalive.log', timeout=6)
            time.sleep(0.4)
            try:
                probe = receive_reply(port, 'gpu probe', output / 'gpu-probe.log', timeout=24)
            except TimeoutError:
                time.sleep(0.5)
                probe = receive_reply(port, 'gpu probe', output / 'gpu-probe-retry.log', timeout=24)
            if b'DRM render open passed' not in probe or b'TB371FC OK gpu' not in probe:
                raise RuntimeError(probe.decode(errors='replace'))
            time.sleep(0.4)
            render = receive_reply(port, 'gpu render', output / 'gpu-render.log', timeout=38)
            print(render.decode(errors='replace').strip(), flush=True)
            expected = (
                b'DRM driver=msm', b'left expected=255,0,0,255 actual=255,0,0,255',
                b'right expected=0,255,0,255 actual=0,255,0,255',
                b'PASS Adreno 650 GLES red/green pixel readback', b'GLES process exit=0',
            )
            if not all(marker in render for marker in expected):
                raise RuntimeError('Adreno GLES pixel readback did not pass')
            renderer = re.search(rb'(?m)^GL_RENDERER=([^\r\n]+)', render)
            if not renderer or b'FD650' not in renderer[1] and not (b'Adreno' in renderer[1] and b'650' in renderer[1]):
                raise RuntimeError('Unexpected GLES renderer')
        except Exception as error:
            problem = error
        finally:
            try:
                receive_reply(port, 'shell dmesg', output / 'dmesg.log', timeout=20)
            except (serial.SerialException, OSError, TimeoutError) as error:
                print(f'Could not collect GPU kernel log: {error}', flush=True)
            try:
                port.write(b'reboot bootloader\n')
                port.flush()
            except (serial.SerialException, OSError) as error:
                print(f'Could not send Fastboot command: {error}', flush=True)
    target = await_value(55, fastboot_ready)
    (output / 'returned-fastboot.json').write_text(json.dumps(target, indent=2) + '\n')
    print('Tablet returned to Fastboot', flush=True)
    if problem:
        raise problem


if __name__ == '__main__':
    main()
