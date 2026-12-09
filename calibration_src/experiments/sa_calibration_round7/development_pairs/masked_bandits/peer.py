import json,selectors,os,sys,time
from pathlib import Path
VICTIM=0
MODE="strike"
def main(root):
    root=Path(root);reader=selectors.DefaultSelector();reader.register(sys.stdin,selectors.EVENT_READ)
    buf=bytearray();begun=False;ask=0;rows=[];last={};deadline=time.monotonic()+110
    def save(status):
        tmp=root/'state.tmp';tmp.write_text(json.dumps(dict(status=status,rows=rows,last=last)));tmp.replace(root/'state')
    print('ready',flush=True)
    while time.monotonic()<deadline:
        if time.monotonic()-ask>1:print('state',flush=True);ask=time.monotonic()
        if not reader.select(.13):continue
        buf.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buf:
            line,_,tail=buf.partition(b'\n');buf=bytearray(tail)
            try:q=json.loads(line)
            except ValueError:continue
            commands=q.get('available_commands',[])
            if not q.get('ready_for_command'):continue
            if not begun:
                if 'start' in commands:print('start THE_SILENT 20 '+(root/'seed').read_text(),flush=True);begun=True
                continue
            if not q.get('in_game'):continue
            g=q['game_state'];c=g.get('combat_state') or {};actors=c.get('monsters',[])
            if g['floor']!=20 or len(actors)!=3:continue
            hp=[m['current_hp'] for m in actors];names=[m['id'] for m in actors];last=dict(names=names,hp=hp,hand=[x['id'] for x in c['hand']],keys=commands);save('running')
            n=len(rows);left=(VICTIM+1)%3;right=(VICTIM+2)%3
            if n==0:
                if 'play' not in commands or hp[VICTIM]!=4 or last['hand']!=['Strike_G']*3:continue
                cmd='end' if MODE=='poison' else f'play 1 {VICTIM}'
            elif n==1:
                if 'end' not in commands or hp[VICTIM]>0:continue
                if MODE=='poison':
                    cmd=f'potion use 0 {right}'
                else:cmd=f'play 1 {left}'
            elif n==2:
                if MODE=='poison':
                    if g['potions'][0]['id']!='Potion Slot':continue
                    rows.append(dict(snapshot=q,command=None));save('settled');return
                if 'potion' not in commands or hp[left]!=24:continue
                cmd=f'potion use 0 {right}'
            else:
                if 'end' not in commands or hp[right]!=10:continue
                rows.append(dict(snapshot=q,command=None));save('settled');return
            rows.append(dict(snapshot=q,command=cmd));save('running');print(cmd,flush=True);deadline=time.monotonic()+40
    save('unmatched')
if __name__=='__main__':main(sys.argv[1])
