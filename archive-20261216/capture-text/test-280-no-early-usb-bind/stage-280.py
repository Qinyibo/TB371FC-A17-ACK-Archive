from pathlib import Path
import sys

source, output = map(Path, sys.argv[1:])
text = source.read_text(encoding='ascii')
old = 'write_attribute "$gadget/UDC" "${udc##*/}"\n'
new = '# Leave UDC unbound until Android FunctionFS is ready.\n'
if text.count(old) != 1:
    raise SystemExit('Expected one early binding')
with output.open('x', encoding='ascii', newline='\n') as stream:
    stream.write(text.replace(old, new, 1))