from pathlib import Path
import sys

source, output = map(Path, sys.argv[1:])
text = source.read_text()
start = '\nremaining=35\nwhile [ "$remaining" -gt 0 ]; do\n'
end = '\ntb371fc_cpufreq_probe() {\n'
if text.count(start) != 1 or text.count(end) != 1:
    raise SystemExit('Unexpected CDC diagnostics block')
before, rest = text.split(start, 1)
cdc, after = rest.split(end, 1)
cdc = start.lstrip('\n') + cdc
cdc_old = '[ "$remaining" -gt 0 ] || abort_transfer "CDC capture unavailable"'
cdc_new = '[ "$remaining" -gt 0 ] || { log "CDC host absent; continuing native UFS boot"; exit 0; }'
relay_old = '[ -e /dev/tb371fc-relay-ready ] || stop \'CDC relay did not start\''
relay_start = '/bin/tb371fc-android-guard relay &\nrelay_pid=$!\n'
relay_job, ready_check = cdc.split(relay_start, 1)
if cdc.count(cdc_old) != 1 or ready_check.count(relay_old) != 1:
    raise SystemExit('Unexpected CDC failure handling')
background = relay_job.replace(cdc_old, cdc_new).replace(
    "|| stop 'CDC raw mode failed'", "|| { log 'CDC raw mode failed'; exit 0; }")
background += 'exec /bin/tb371fc-android-guard relay\n'
script = before + '\n# CDC capture is diagnostic and never gates native UFS boot.\n(\n' + ''.join(
    '    ' + line if line.strip() else line for line in background.splitlines(keepends=True)
) + ') &\n' + end + after
with output.open('x', encoding='ascii', newline='\n') as stream:
    stream.write(script)