"""The menu probe's entire command vocabulary. It cannot create a game or consume a seed."""
import json,select,sys,time
from pathlib import Path

def main(dest):
    dest=Path(dest);print('ready',flush=True);when=time.monotonic()+0.5
    while True:
        waiting=max(0,when-time.monotonic())
        inp,_,_=select.select([sys.stdin],[],[],waiting)
        if inp:
            line=sys.stdin.readline()
            if not line:return
            try:state=json.loads(line)
            except ValueError:continue
            with (dest/'protocol.jsonl').open('a') as out:out.write(json.dumps(state)+'\n')
            if state.get('in_game') is False and 'start' in state.get('available_commands',()):
                (dest/'menu.json').write_text(json.dumps(state));return
        if time.monotonic()>=when:
            print('state',flush=True);when=time.monotonic()+1
if __name__=='__main__':main(sys.argv[1])
