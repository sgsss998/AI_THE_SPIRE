"""Start one offscreen Silent run, then let the original damage callbacks finish."""
import json,sys
from pathlib import Path
root=Path(sys.argv[1])
print('ready',flush=True);started=False
for line in sys.stdin:
    try:raw=json.loads(line)
    except ValueError:continue
    if not started and 'start' in raw.get('available_commands',[]):
        started=True;print('start THE_SILENT 20 '+(root/'seed').read_text(),flush=True)
