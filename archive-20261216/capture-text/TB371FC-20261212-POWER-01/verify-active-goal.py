from pathlib import Path
import re,html,difflib
s=Path('<HOST-HOME>/.codex/attachments/9659191e-2c6a-4be0-8867-9351894c93a2/goal-objective.md').read_text(encoding='utf8').splitlines()
b=Path('TB371FC-A17-LONG-RUN-V3.md').read_text(encoding='utf8').splitlines()
t=[re.sub(r'\\([\\.*_\\#\[\]{}\x60()\->|+!~:])',r'\1',html.unescape(x.removesuffix(chr(92)))) for x in s]
print(len(s),len(b),'lines matching after format normalization',sum(a==b1 for a,b1 in zip(b,t)))
for i,(a,b1) in enumerate(zip(b,t),1):
    if a!=b1:print(i,' '.join(x[0]+x[2:] for x in difflib.ndiff(a,b1) if x[0]!=' ')[:120])
print(*t[-3:],sep='\n')
