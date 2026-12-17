import base64
import json
import os
from pathlib import Path
import re
import struct
import sys
import time

import serial

run = Path(os.environ["TB371FC_BOARD_RUN"]).resolve()
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "host"))
from device_helper import (  # noqa: E402
    FASTBOOT, await_value, fastboot_ready, invoke, receive_reply, runner,
    uploader, wait_for_stage2,
)

EVENT = struct.Struct('<qqHHi')
ABS_MT_POSITION_X = 53
ABS_MT_POSITION_Y = 54
ABS_MT_TRACKING_ID = 57


def decode_events(reply):
    marker = re.search(rb'(?m)^TB371FC TOUCH EVENTS (\d+)\r?\n([A-Za-z0-9+/=\r\n]*?)^TB371FC TOUCH EVENTS END\r?$', reply)
    if not marker or b'TB371FC OK touch' not in reply:
        raise RuntimeError('Malformed touch reply')
    payload = base64.b64decode(b''.join(marker[2].split()), validate=True)
    if len(payload) != EVENT.size * int(marker[1]):
        raise RuntimeError('Touch event byte count does not match the reported count')
    return [{'seconds': sec, 'microseconds': usec, 'type': kind, 'code': code, 'value': value}
            for sec, usec, kind, code, value in EVENT.iter_unpack(payload)]


def main():
    output = run / ('test-001' if len(sys.argv) == 1 else sys.argv[1])
    output.mkdir(exist_ok=False)
    candidate = run / 'candidate'
    manifest = previous / 'candidate/modules.sha256'
    image = candidate / 'tb371fc-source-recovery.img'
    digest, name = (candidate / 'recovery.sha256').read_text().split()
    if name != image.name:
        raise ValueError('Unexpected recovery manifest image')
    runner.verify_image(image, digest)
    modules = [previous / 'candidate/tb371fc-ktz8866.ko', previous / 'candidate/panel-novatek-nt36523.ko', candidate / 'nt36523_ts.ko']
    verified_modules = [(path, *uploader.identify(path, manifest)) for path in modules]
    preflight = await_value(12, fastboot_ready)
    (output / 'preflight.json').write_text(json.dumps({**preflight, 'candidate_sha256': digest}, indent=2) + '\n')
    flash = invoke(FASTBOOT, 'flash', 'recovery_a', str(image), timeout=40)
    (output / 'flash.log').write_text(flash)
    print(flash, end='', flush=True)
    boot = invoke(FASTBOOT, 'reboot', 'recovery')
    (output / 'reboot-recovery.log').write_text(boot)
    port, report = wait_for_stage2(output)
    (output / 'stage2-cdc-complete.log').write_bytes(report)
    problem = None
    with port:
        try:
            for module, data, sha, release in verified_modules:
                if f'kernel: {release}'.encode() not in report:
                    raise RuntimeError(f'Unexpected running kernel for {module.name}')
                print(f'Loading {module.name} for {release}', flush=True)
                port.timeout = 0.025
                uploader.upload(port, module.name, data, sha, release, True)
                port.timeout = 0.12
            status = receive_reply(port, 'touch status', output / 'touch-status.log')
            if b'Novatek input ready:' not in status or b'TB371FC OK touch' not in status:
                raise RuntimeError(status.decode(errors='replace'))
            receive_reply(port, 'display pattern', output / 'pattern.log')
            print('TOUCH_READY: Novatek evdev is live. Touch and swipe now.', flush=True)
            deadline = time.monotonic() + 130
            combined = []
            for attempt in range(1, 13):
                if time.monotonic() >= deadline:
                    break
                reply = receive_reply(port, 'touch sample', output / f'touch-sample-{attempt:02d}.log', timeout=19)
                events = decode_events(reply)
                if not events:
                    continue
                combined.extend(events)
                coordinates = {event['code'] for event in combined if event['type'] == 3}
                contacts = [event for event in combined if (event['type'], event['code']) == (3, ABS_MT_TRACKING_ID) and event['value'] >= 0]
                if {ABS_MT_POSITION_X, ABS_MT_POSITION_Y} <= coordinates and contacts:
                    print(f'Captured {len(combined)} evdev events with X/Y and {len(contacts)} touch contacts.', flush=True)
                    (output / 'touch-events.json').write_text(json.dumps(combined, indent=2) + '\n')
                    break
            else:
                print('Touch sampling loop exhausted', flush=True)
            if not (output / 'touch-events.json').exists():
                if combined:
                    (output / 'touch-events-partial.json').write_text(json.dumps(combined, indent=2) + '\n')
                raise RuntimeError('No touch sample with complete X/Y and contact ID')
        except Exception as error:
            problem = error
        finally:
            try:
                receive_reply(port, 'shell dmesg', output / 'dmesg.log', timeout=20)
            except (serial.SerialException, OSError, TimeoutError) as error:
                print(f'Could not collect final kernel log: {error}', flush=True)
            try:
                port.write(b'reboot bootloader\n')
                port.flush()
            except (serial.SerialException, OSError) as error:
                print(f'Could not send Fastboot command: {error}', flush=True)
    identity = await_value(55, fastboot_ready)
    (output / 'returned-fastboot.json').write_text(json.dumps(identity, indent=2) + '\n')
    print('Tablet returned to Fastboot', flush=True)
    if problem:
        raise problem


if __name__ == '__main__':
    main()
