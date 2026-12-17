#!/usr/bin/env python3
"""Watch the TB371FC USB gadget and dump full descriptors whenever anything changes.

Read-only: asks for descriptors only, never claims an interface, never sends data.

Why: the Windows PnP tree only shows a parent node, so it cannot tell whether an
ADB interface (class ff/42/01) exists inside the composite. This records the real
configuration/interface/endpoint set at every re-enumeration, which is the only
way to separate "adb function not bound" from "adb interface present but not
enumerated by Windows".
"""
import argparse
import json
import sys
import time
from datetime import datetime

import usb.core
import usb.util

try:
    import libusb_package
    BACKEND = libusb_package.get_libusb1_backend()
except Exception:
    BACKEND = None

WANT = {0x1D6B, 0x18D1}


def describe(dev):
    try:
        configs = list(dev)
    except Exception as e:
        return {'error': str(e)}
    out = {
        'vid': f'{dev.idVendor:04x}',
        'pid': f'{dev.idProduct:04x}',
        'bcdDevice': f'{dev.bcdDevice:#06x}',
        'speed': str(dev.speed),
        'deviceClass': f'{dev.bDeviceClass:#04x}/{dev.bDeviceSubClass:#04x}/{dev.bDeviceProtocol:#04x}',
        'configs': [],
    }
    try:
        out['product'] = usb.util.get_string(dev, dev.iProduct)
        out['serial'] = usb.util.get_string(dev, dev.iSerialNumber)
    except Exception:
        pass
    for cfg in configs:
        c = {'value': cfg.bConfigurationValue, 'interfaces': []}
        try:
            c['attrs'] = f'{cfg.bmAttributes:#04x}'
            c['maxpower_mA'] = cfg.bMaxPower * 2
        except Exception:
            pass
        for intf in cfg:
            itf = {
                'num': intf.bInterfaceNumber,
                'alt': intf.bAlternateSetting,
                'class': f'{intf.bInterfaceClass:#04x}',
                'subclass': f'{intf.bInterfaceSubClass:#04x}',
                'protocol': f'{intf.bInterfaceProtocol:#04x}',
                'is_adb': (intf.bInterfaceClass == 0xFF
                           and intf.bInterfaceSubClass == 0x42
                           and intf.bInterfaceProtocol == 0x01),
                'endpoints': [],
            }
            for ep in intf:
                itf['endpoints'].append({
                    'addr': f'{ep.bEndpointAddress:#04x}',
                    'type': usb.util.endpoint_type(ep.bmAttributes),
                    'maxpkt': ep.wMaxPacketSize,
                })
            c['interfaces'].append(itf)
        out['configs'].append(c)
    return out


def signature(devs):
    sig = []
    for d in devs:
        sig.append((d.get('vid'), d.get('pid'),
                    tuple((c['value'], tuple((i['num'], i['class'], i['subclass'], i['protocol'])
                                             for i in c['interfaces']))
                          for c in d.get('configs', []))))
    return tuple(sorted(sig))


def log(path, obj):
    line = json.dumps(obj, ensure_ascii=False)
    with open(path, 'a', encoding='utf-8') as f:
        f.write(line + '\n')
        f.flush()


def snapshot():
    devs = []
    try:
        found = list(usb.core.find(find_all=True, backend=BACKEND))
    except Exception as e:
        return None, str(e)
    for dev in found:
        if dev.idVendor in WANT:
            devs.append(describe(dev))
    return devs, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--seconds', type=int, default=900)
    ap.add_argument('--interval', type=float, default=0.4)
    args = ap.parse_args()

    deadline = time.monotonic() + args.seconds
    last_sig = None
    events = 0
    log(args.out, {'kind': 'watch_start', 'utc': datetime.now().astimezone().isoformat()})

    while time.monotonic() < deadline:
        devs, err = snapshot()
        now = datetime.now().astimezone().isoformat()
        if err:
            log(args.out, {'kind': 'sample_failed', 'utc': now, 'error': err})
            time.sleep(args.interval)
            continue

        sig = signature(devs)
        if sig != last_sig:
            events += 1
            record = {'kind': 'usb_descriptors', 'utc': now, 'seq': events, 'devices': devs}
            adb = any(i.get('is_adb') for d in devs for c in d.get('configs', []) for i in c['interfaces'])
            record['has_adb_interface'] = adb
            log(args.out, record)
            if adb:
                log(args.out, {'kind': 'ADB_INTERFACE_SEEN', 'utc': now})
            last_sig = sig
        time.sleep(args.interval)

    log(args.out, {'kind': 'watch_end', 'utc': datetime.now().astimezone().isoformat(), 'events': events})
    return 0


if __name__ == '__main__':
    sys.exit(main())
