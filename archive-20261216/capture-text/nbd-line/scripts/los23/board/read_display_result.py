import json
from pathlib import Path
import re
import sys


def main():
    run = Path(sys.argv[1])
    display = (run / 'display-after-pattern.log').read_text()
    expected_drivers = (
        'ae94000.dsi driver=msm_dsi', 'ae96000.dsi driver=msm_dsi',
        'ae94400.phy driver=msm_dsi_phy', 'ae96400.phy driver=msm_dsi_phy',
        'ae94000.dsi.0 driver=panel-novatek-nt36523',
    )
    assert all(marker in display for marker in expected_drivers), 'Some display drivers are unbound'
    assert re.search(r'(?m)^connected$', display) and '2944x1840' in display, 'No connected native-resolution pipe'
    assert re.search(r'(?m)^\s*mode: "2944x1840": 120\s', display), 'No active 120 Hz mode'
    resource_line = re.search(r'(?m)^\s*dsc=([^\n]+)$', display)
    dsc_count = sum(entry.isdecimal() for entry in resource_line[1].split()) if resource_line else 0
    assert dsc_count == 2, 'The DPU did not allocate two DSC blocks'
    pattern_name = 'pattern-retry.log' if (run / 'pattern-retry.log').exists() else 'pattern.log'
    pattern = (run / pattern_name).read_text()
    hashes = re.search(r'pattern sha256=([0-9a-f]{64}) readback sha256=([0-9a-f]{64})', pattern)
    assert hashes and hashes[1] == hashes[2] and 'TB371FC OK display' in pattern, 'Framebuffer readback did not match'
    brightness = {}
    for setting in ('low', 'high', 'restore'):
        reply = (run / f'brightness-{setting}.log').read_text()
        level = re.search(r'before=(\d+) requested=(\d+) actual=(\d+) bl_power=0', reply)
        assert level and level[2] == level[3] and 'TB371FC OK display' in reply, f'Brightness {setting} failed'
        chips = re.findall(r'KTZ8866 (primary|secondary) \S+ register readback:\s*04: ([0-9a-f]{2})\s*05: ([0-9a-f]{2})\s*08: ([0-9a-f]{2})', reply)
        actual = int(level[3])
        assert {role for role, _, _, _ in chips} == {'primary', 'secondary'}, f'Missing {setting} chip readback'
        for role, lsb, msb, enable in chips:
            reg_value = (int(msb, 16) << 3) | (int(lsb, 16) & 7)
            assert reg_value == actual and int(enable, 16) & 0x40, f'{role} register mismatch at {setting}'
        brightness[setting] = {'previous': int(level[1]), 'actual': actual}
    assert brightness['low']['actual'] == 511 and brightness['high']['actual'] == 1535, 'Unexpected low/high brightness'
    assert brightness['restore']['actual'] == brightness['low']['previous'], 'Initial brightness not restored'
    summary = {'panel': 'Tianma NT36532', 'dsi_hosts': 2, 'dsi_phys': 2, 'dsc_blocks': dsc_count, 'mode': '2944x1840@120',
               'framebuffer_sha256': hashes[1], 'brightness': brightness}
    (run / 'display-result.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
