import json
import os
from pathlib import Path
import re
import sys

import serial

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "host"))
from device_helper import (
    FASTBOOT, await_value, fastboot_ready, invoke, runner,
    test_display, wait_for_stage2,
)


def main():
    run = Path(os.environ["TB371FC_BOARD_RUN"]).resolve()
    candidate = run / 'candidate'
    output = run / 'test-001'
    output.mkdir(exist_ok=False)
    image = candidate / 'tb371fc-source-recovery.img'
    digest, name = (candidate / 'SHA256SUMS').read_text().split()
    if name != image.name:
        raise ValueError('Unexpected recovery manifest image')
    runner.verify_image(image, digest)
    identity = await_value(12, fastboot_ready)
    (output / 'device-preflight.json').write_text(json.dumps({**identity, 'candidate_sha256': digest}, indent=2) + '\n')
    flash = invoke(FASTBOOT, 'flash', 'recovery_a', str(image), timeout=40)
    (output / 'flash.log').write_text(flash)
    print(flash, end='', flush=True)
    boot = invoke(FASTBOOT, 'reboot', 'recovery')
    (output / 'reboot-recovery.log').write_text(boot)
    port, report = wait_for_stage2(output)
    with port:
        try:
            report = report.replace(b'\r\n', b'\n').rsplit(b'\nTB371FC-LINUX618-DIAG\n', 1)[-1]
            if report.startswith(b'kernel: '):
                report = b'TB371FC-LINUX618-DIAG\n' + report
            (output / 'stage2-report.log').write_bytes(report)
            release = re.search(rb'(?m)^kernel: (6\.18\.64-[^\s]+)$', report)
            if release is None or b'\nonline CPUs: 0-7\n' not in report or b'hardware watchdog armed' not in report:
                raise RuntimeError('Unexpected Stage-2 kernel, CPU count or watchdog status')
            if not all(re.search(rb'(?m)^\s+\d+\s+\d+\s+\d+\s+sd' + letter + rb'$', report) for letter in (b'a', b'b', b'c', b'd', b'e', b'f')):
                raise RuntimeError('Unexpected UFS census')
            print(f'Stage-2 {release[1].decode()} report complete', flush=True)
            test_display(port, output, candidate / 'modules.sha256', [
                candidate / 'tb371fc-ktz8866.ko', candidate / 'panel-novatek-nt36523.ko',
            ])
        finally:
            try:
                port.write(b'reboot bootloader\n')
                port.flush()
            except (serial.SerialException, OSError) as error:
                print(f'Could not send Stage-2 Fastboot command: {error}', flush=True)
    identity = await_value(55, fastboot_ready)
    (output / 'returned-fastboot.json').write_text(json.dumps(identity, indent=2) + '\n')
    print('Tablet returned to Fastboot', flush=True)


if __name__ == '__main__':
    main()
