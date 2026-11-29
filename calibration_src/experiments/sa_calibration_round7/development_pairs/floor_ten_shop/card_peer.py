"""Start the original client on the recorded seed; the patch invokes its normal card reward factory."""
from pathlib import Path
import json,sys

root=Path(sys.argv[1])
display=json.loads((root/'source').read_text())['display'];started=False
print('ready',flush=True)
for line in sys.stdin:
    try:msg=json.loads(line)
    except ValueError:continue
    if not started and 'start' in msg.get('available_commands',[]):
        print('start THE_SILENT 20 '+display,flush=True);started=True
